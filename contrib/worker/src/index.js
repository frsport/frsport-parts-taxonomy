// Contribution gateway for a public taxonomy site (reusable: change vars in wrangler.jsonc).
// Flow: email code -> session cookie -> proposal -> GitHub issue (label "proposal") or queue.
// No emails are ever written to GitHub. Secrets (Worker secrets): RESEND_API_KEY, PEPPER, ADMIN_KEY,
// TURNSTILE_SECRET (optional), GITHUB_TOKEN (optional; without it proposals are queued and filed by review-once).

const TYPES = ['new_term', 'missing_term', 'rename', 'synonym', 'mapping_fix', 'move', 'vehicle', 'brand', 'attribute', 'part_vehicle_link', 'combined', 'other'];
const COOKIE = '__Host-frs_session';
const enc = new TextEncoder();

const json = (obj, status = 200, headers = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...headers } });
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
async function hmac(key, msg) {
  const k = await crypto.subtle.importKey('raw', enc.encode(key), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', k, enc.encode(msg)));
}
async function sha256(msg) { return hex(await crypto.subtle.digest('SHA-256', enc.encode(msg))); }
const randHex = (n) => hex(crypto.getRandomValues(new Uint8Array(n)));
function safeEq(a, b) {
  if (a.length !== b.length) return false;
  let r = 0; for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}
const now = () => Math.floor(Date.now() / 1000);
const day = () => new Date().toISOString().slice(0, 10);
const hour = () => new Date().toISOString().slice(0, 13);
const lim = (env, k, d) => parseInt(env[k] || d, 10);
const EMAIL_RE = /^[^\s@<>"'`,;]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$/;

async function bump(env, k, bucket, max) {
  // atomic increment; returns false when the limit is already used up
  const r = await env.DB.prepare('INSERT INTO rate (k,bucket,n) VALUES (?,?,1) ON CONFLICT(k,bucket) DO UPDATE SET n=n+1 RETURNING n').bind(k, bucket).first();
  return r.n <= max;
}

function emailAllowed(env, email) {
  if ((env.EMAIL_MODE || 'allowlist') === 'open') return true;
  const dom = email.split('@')[1];
  return (env.EMAIL_ALLOW || '').toLowerCase().split(',').map((s) => s.trim()).filter(Boolean).some((a) => a === email || a === dom);
}

async function turnstileOk(env, token, ip) {
  if (!env.TURNSTILE_SECRET) return true; // Turnstile is optional
  if (!token) return false;
  const body = new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token, remoteip: ip });
  const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body });
  return !!(await r.json()).success;
}

async function sendCode(env, email, code) {
  const text = `Your FR SPORT Taxonomy verification code is ${code}.\n\nIt expires in 10 minutes. If you did not ask for it, ignore this email.\n`;
  const html = `<p>Your FR SPORT Taxonomy verification code is:</p><p style="font-size:28px;letter-spacing:4px"><b>${code}</b></p><p>It expires in 10 minutes. If you did not ask for it, ignore this email.</p>`;
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, 'content-type': 'application/json' },
    body: JSON.stringify({ from: env.FROM_EMAIL, to: [email], subject: `Your verification code: ${code}`, text, html }),
  });
  if (!r.ok) throw new Error(`resend ${r.status}`);
}

async function session(env, request) {
  const m = /(?:^|;\s*)__Host-frs_session=([a-f0-9]{64})/.exec(request.headers.get('cookie') || '');
  if (!m) return null;
  const row = await env.DB.prepare('SELECT s.email_hash, v.email FROM sessions s JOIN verified_emails v USING(email_hash) WHERE s.token_hash=? AND s.expires_at>?')
    .bind(await sha256(m[1]), now()).first();
  return row || null;
}

const cleanText = (s, max) => String(s ?? '').replace(/\r/g, '').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').trim().slice(0, max);

function issueBody(p) {
  // user text is untrusted: quote it, break @mentions and HTML, keep one machine-readable marker
  const q = (s) => s.replace(/@/g, '@\u200b').replace(/</g, '&lt;').split('\n').map((l) => '> ' + l).join('\n');
  const meta = JSON.stringify({ v: 1, id: p.id, type: p.type, term: p.term_id || null, ref: p.ref });
  return [
    `**Type:** ${p.type}`,
    `**Term:** ${p.term_id || 'not given'}`,
    `**Evidence:** ${p.evidence_url || 'none given'}`,
    `**Submitter ref:** \`${p.ref}\` (hashed; the email is private)`,
    '', '### Proposal', q(p.proposal), '',
    '_Filed from the site form by a verified email. The review panel will research it against AGENTS.md. Nothing is merged or deployed without the maintainer._',
    `<!-- taxonomy-proposal ${meta.replace(/--/g, '- -')} -->`,
  ].join('\n');
}

async function fileIssue(env, p) {
  const title = `[proposal] ${p.type}${p.term_id ? ' ' + p.term_id : ''}: ${p.proposal.split('\n')[0].slice(0, 80)}`.replace(/@/g, '@\u200b');
  const r = await fetch(`https://api.github.com/repos/${env.REPO}/issues`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, accept: 'application/vnd.github+json', 'user-agent': 'frsport-contrib-gateway', 'content-type': 'application/json' },
    body: JSON.stringify({ title, body: issueBody(p), labels: ['proposal', `proposal:${p.type}`] }),
  });
  if (!r.ok) throw new Error(`github ${r.status}`);
  const j = await r.json();
  return { number: j.number, url: j.html_url };
}

async function readJson(request) {
  if (!/application\/json/.test(request.headers.get('content-type') || '')) return null;
  const origin = request.headers.get('origin');
  if (origin && origin !== new URL(request.url).origin) return null; // same-origin only
  try { return await request.json(); } catch { return null; }
}

async function handle(request, env) {
  const url = new URL(request.url);
  const path = url.pathname;
  const ip = request.headers.get('cf-connecting-ip') || '0.0.0.0';
  const ipHash = (await hmac(env.PEPPER, 'ip:' + ip)).slice(0, 16);

  if (path.startsWith('/api/admin/')) {
    const auth = request.headers.get('authorization') || '';
    if (!env.ADMIN_KEY || !safeEq(auth, `Bearer ${env.ADMIN_KEY}`)) return json({ error: 'forbidden' }, 403);
    if (path === '/api/admin/queue' && request.method === 'GET') {
      const rows = await env.DB.prepare("SELECT id,ref,type,term_id,proposal,evidence_url,created_at FROM proposals WHERE status='queued' ORDER BY created_at LIMIT 50").all();
      return json({ proposals: rows.results });
    }
    if (path === '/api/admin/filed' && request.method === 'POST') {
      const b = await request.json();
      await env.DB.prepare("UPDATE proposals SET status='filed', issue_number=?, issue_url=? WHERE id=?").bind(b.issue_number | 0, String(b.issue_url || ''), String(b.id)).run();
      return json({ ok: true });
    }
    return json({ error: 'not found' }, 404);
  }

  if (path === '/api/config' && request.method === 'GET')
    return json({ types: TYPES, turnstile_sitekey: env.TURNSTILE_SITEKEY || null, email_mode: env.EMAIL_MODE || 'allowlist' });

  if (path === '/api/me' && request.method === 'GET') {
    const s = await session(env, request);
    if (!s) return json({ verified: false });
    const [u, d] = s.email.split('@');
    return json({ verified: true, email: `${u.slice(0, 2)}***@${d}` });
  }

  if (request.method !== 'POST') return json({ error: 'not found' }, 404);
  const body = await readJson(request);
  if (!body) return json({ error: 'bad request' }, 400);

  if (path === '/api/logout') {
    return json({ ok: true }, 200, { 'set-cookie': `${COOKIE}=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax` });
  }

  if (path === '/api/verify/start') {
    const email = cleanText(body.email, 254).toLowerCase();
    if (!EMAIL_RE.test(email)) return json({ error: 'Enter a valid email address.' }, 400);
    if (!(await turnstileOk(env, body.turnstile, ip))) return json({ error: 'Please complete the human check.' }, 400);
    if (!emailAllowed(env, email)) return json({ error: 'Email sign-up is not open to the public yet. Please open an issue on GitHub in the meantime.' }, 403);
    const eh = await hmac(env.PEPPER, 'email:' + email);
    if (!(await bump(env, 'code:email:' + eh, hour(), lim(env, 'LIMIT_CODES_PER_EMAIL_HOUR', 5))) ||
        !(await bump(env, 'code:ip:' + ipHash, day(), lim(env, 'LIMIT_CODES_PER_IP_DAY', 20))))
      return json({ error: 'Too many codes requested. Try again later.' }, 429);
    const code = String(crypto.getRandomValues(new Uint32Array(1))[0] % 1000000).padStart(6, '0');
    await env.DB.prepare('INSERT INTO email_codes (email_hash,code_hash,expires_at,attempts) VALUES (?,?,?,0) ON CONFLICT(email_hash) DO UPDATE SET code_hash=excluded.code_hash, expires_at=excluded.expires_at, attempts=0')
      .bind(eh, await hmac(env.PEPPER, `code:${eh}:${code}`), now() + 600).run();
    try { await sendCode(env, email, code); } catch (e) { return json({ error: 'Could not send the email. Try again later.' }, 502); }
    return json({ ok: true });
  }

  if (path === '/api/verify/confirm') {
    const email = cleanText(body.email, 254).toLowerCase();
    const code = cleanText(body.code, 6);
    if (!EMAIL_RE.test(email) || !/^\d{6}$/.test(code)) return json({ error: 'Enter the 6-digit code.' }, 400);
    const eh = await hmac(env.PEPPER, 'email:' + email);
    const row = await env.DB.prepare('SELECT code_hash,expires_at,attempts FROM email_codes WHERE email_hash=?').bind(eh).first();
    if (!row || row.expires_at < now() || row.attempts >= 5) return json({ error: 'That code expired. Request a new one.' }, 400);
    await env.DB.prepare('UPDATE email_codes SET attempts=attempts+1 WHERE email_hash=?').bind(eh).run();
    if (!safeEq(row.code_hash, await hmac(env.PEPPER, `code:${eh}:${code}`))) return json({ error: 'Wrong code.' }, 400);
    await env.DB.prepare('DELETE FROM email_codes WHERE email_hash=?').bind(eh).run();
    await env.DB.prepare('INSERT INTO verified_emails (email_hash,email,verified_at) VALUES (?,?,?) ON CONFLICT(email_hash) DO UPDATE SET verified_at=excluded.verified_at').bind(eh, email, now()).run();
    const token = randHex(32);
    await env.DB.prepare('INSERT INTO sessions (token_hash,email_hash,expires_at) VALUES (?,?,?)').bind(await sha256(token), eh, now() + 30 * 86400).run();
    return json({ ok: true }, 200, { 'set-cookie': `${COOKIE}=${token}; Path=/; Max-Age=${30 * 86400}; Secure; HttpOnly; SameSite=Lax` });
  }

  if (path === '/api/proposals') {
    const s = await session(env, request);
    if (!s) return json({ error: 'Verify your email first.' }, 401);
    if (body.website) return json({ ok: true }); // honeypot
    const type = String(body.type || '');
    if (!TYPES.includes(type)) return json({ error: 'Pick a type.' }, 400);
    const termId = cleanText(body.term_id, 20).toUpperCase();
    if (termId && !/^FRS-[TCVBA]-\d{4,}$/.test(termId)) return json({ error: 'Target id looks like FRS-T-0001, FRS-V-0001, FRS-B-0001, or FRS-A-0001 (or leave empty for new).' }, 400);
    if (!['new_term', 'vehicle', 'brand', 'attribute', 'combined', 'other'].includes(type) && !termId) return json({ error: 'This type needs an existing target id.' }, 400);
    if (type === 'missing_term' && !termId) return json({ error: 'Pick the closest existing term, then send the name you need.' }, 400);
    let proposal = cleanText(body.proposal, 2000);
    if (type === 'missing_term') {
      const proposed = cleanText(body.proposed_name, 80);
      const ptitle = cleanText(body.product_title, 200);
      const psku = cleanText(body.product_sku, 80);
      if (!proposed) return json({ error: 'Tell us the part name you need.' }, 400);
      if (!ptitle && !psku) return json({ error: 'Add a product title or SKU so we can retag it when the term is added.' }, 400);
      const lines = [`Proposed name: ${proposed}`, `Closest term: ${termId || ''}`];
      if (ptitle) lines.push(`Product title: ${ptitle}`);
      if (psku) lines.push(`Product SKU: ${psku}`);
      if (proposal) lines.push('', proposal);
      proposal = lines.join('\n');
    }
    if (proposal.length < 10) return json({ error: 'Describe the change in at least a sentence.' }, 400);
    let evidence = cleanText(body.evidence_url, 500);
    if (evidence && !/^https?:\/\/[^\s<>"']+$/.test(evidence)) return json({ error: 'Evidence must be a web link starting with http(s)://.' }, 400);
    if (/\b(pies|pcdb|aces|vcdb|padb)\b/i.test(proposal)) return json({ error: 'Please describe the change in your own words without licensed catalog names or ids.' }, 400);
    if (!(await bump(env, 'prop:email:' + s.email_hash, day(), lim(env, 'LIMIT_PROPOSALS_PER_EMAIL_DAY', 5))) ||
        !(await bump(env, 'prop:ip:' + ipHash, day(), lim(env, 'LIMIT_PROPOSALS_PER_IP_DAY', 10))) ||
        !(await bump(env, 'prop:all', day(), lim(env, 'LIMIT_PROPOSALS_GLOBAL_DAY', 200))))
      return json({ error: 'Daily limit reached. Please try again tomorrow.' }, 429);
    const p = { id: randHex(8), ref: 'u_' + s.email_hash.slice(0, 10), type, term_id: termId || null, proposal, evidence_url: evidence || null };
    await env.DB.prepare("INSERT INTO proposals (id,ref,type,term_id,proposal,evidence_url,status,created_at) VALUES (?,?,?,?,?,?,'queued',?)")
      .bind(p.id, p.ref, p.type, p.term_id, p.proposal, p.evidence_url, now()).run();
    if (env.GITHUB_TOKEN) {
      try {
        const i = await fileIssue(env, p);
        await env.DB.prepare("UPDATE proposals SET status='filed', issue_number=?, issue_url=? WHERE id=?").bind(i.number, i.url, p.id).run();
        return json({ ok: true, filed: true, issue_url: i.url });
      } catch (e) { /* stays queued; review-once files it */ }
    }
    return json({ ok: true, filed: false, queued: true });
  }
  return json({ error: 'not found' }, 404);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(request);
    try { return await handle(request, env); } catch (e) { return json({ error: 'Server error' }, 500); }
  },
};
