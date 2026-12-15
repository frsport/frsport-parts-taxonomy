// Run with Node 24 using node --test contrib/worker/test.mjs. No network or real mail.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import worker from './src/index.js';

const origin = 'https://taxonomy.example.org';
const email = 'visitor@example.org';
const load = path => readFileSync(new URL(path, import.meta.url), 'utf8');

test('production releases keep the API, assets and database together, isolated from preview', () => {
  const config = file => JSON.parse(load(file).replace(/^\s*\/\/.*$/gm, ''));
  const live = config('../../wrangler.jsonc');
  const preview = config('./wrangler.jsonc');
  assert.equal(live.main, 'contrib/worker/src/index.js');
  assert.equal(live.assets.binding, 'ASSETS');
  assert.ok(live.assets.run_worker_first.includes('/api/*'));
  const database = cfg => cfg.d1_databases.find(d => d.binding === 'DB');
  assert.equal(database(live).database_name, 'frsport-taxonomy-contrib');
  assert.notEqual(database(live).database_id, database(preview).database_id);
  assert.equal(preview.vars.EMAIL_MODE, 'allowlist');
  assert.ok(live.vars.TURNSTILE_SITEKEY && live.vars.FROM_EMAIL);
  assert.ok(live.vars.LIMIT_CODES_GLOBAL_DAY > 0);
});

function fixture(t) {
  const db = new DatabaseSync(':memory:');
  db.exec(load('./schema.sql'));
  t.after(() => db.close());
  const queries = new Map();
  const env = {
    EMAIL_MODE: 'open', FROM_EMAIL: 'no-reply@example.org', REPO: 'example/taxonomy',
    PEPPER: crypto.randomUUID(), ADMIN_KEY: crypto.randomUUID(),
    RESEND_API_KEY: crypto.randomUUID(), TURNSTILE_SECRET: crypto.randomUUID(), TURNSTILE_SITEKEY: 'example',
    DB: { prepare(sql) {
      return { bind(...args) {
        queries.set(sql, args);
        const stmt = db.prepare(sql);
        return {
          first: () => stmt.get(...args) || null,
          run: () => stmt.run(...args),
          all: () => ({ results: stmt.all(...args) }),
        };
      }, all() {
        queries.set(sql, []);
        return { results: db.prepare(sql).all() };
      } };
    } },
  };
  const sent = [];
  const provider = { success: true, hostname: new URL(origin).hostname, action: 'taxonomy_email' };
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    if (url === 'https://challenges.cloudflare.com/turnstile/v0/siteverify') {
      assert.equal(options.body.get('response'), 'example-challenge');
      return Response.json(provider);
    }
    assert.equal(url, 'https://api.resend.com/emails');
    if (provider.down) return Response.json({}, { status: 503 });
    const message = JSON.parse(options.body);
    const code = message.text.match(/\b\d{6}\b/)[0];
    assert.ok(message.html.includes(code));
    assert.ok(!message.subject.includes(code));
    sent.push({ to: message.to, code });
    return Response.json({ id: 'test-message' });
  });
  async function request(route, data, headers = {}) {
    const req = new Request(origin + '/api/' + route, {
      method: data ? 'POST' : 'GET',
      headers: { origin, 'content-type': 'application/json', ...headers },
      body: data && JSON.stringify(data),
    });
    const response = await worker.fetch(req, env);
    assert.equal(response.headers.get('cache-control'), 'no-store');
    return { status: response.status, body: await response.json(), cookie: response.headers.get('set-cookie') };
  }
  const start = (address = email) => request('verify/start', { email: address, turnstile: 'example-challenge' });
  const confirm = (code = sent.at(-1).code) => request('verify/confirm', { email, code });
  async function login() {
    assert.equal((await start()).status, 200);
    const result = await confirm();
    assert.equal(result.status, 200);
    assert.match(result.cookie, /^__Host-frs_session=[a-f0-9]{64}; Path=\/; Max-Age=2592000; Secure; HttpOnly; SameSite=Lax$/);
    return { cookie: result.cookie.split(';')[0] };
  }
  return { db, env, queries, sent, provider, request, start, confirm, login };
}

test('outside contributors can verify, queue a suggestion, and sign out without GitHub', async t => {
  const { request, env, login, sent, db } = fixture(t);
  const config = await request('config');
  assert.equal(config.body.email_available, true);
  assert.equal(config.body.email_mode, 'open');
  assert.ok(!JSON.stringify(config.body).includes(env.RESEND_API_KEY));
  const auth = await login();
  assert.deepEqual(sent[0].to, [email]);
  assert.equal((await request('me', null, auth)).body.verified, true);
  const draft = { type: 'synonym', term_id: 'frs-t-0019', proposal: 'Add a short name from this public example.' };
  assert.equal((await request('proposals', draft)).status, 401);
  const result = await request('proposals', draft, auth);
  assert.equal(result.body.queued, true);
  assert.match(result.body.reference, /^[0-9a-f]{16}$/);
  assert.equal((await request('admin/queue')).status, 403);
  const admin = { authorization: 'Bearer ' + env.ADMIN_KEY };
  const queue = (await request('admin/queue', null, admin)).body.proposals;
  assert.equal(queue.length, 1);
  assert.equal(queue[0].id, result.body.reference);
  assert.equal(queue[0].term_id, 'FRS-T-0019');
  assert.ok(!JSON.stringify(queue).includes(email));
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM email_codes').get().n, 0);
  assert.equal((await request('logout', {}, auth)).status, 200);
  assert.equal((await request('me', null, auth)).body.verified, false);
  assert.equal((await request('proposals', draft, auth)).status, 401);
});

test('the public form needs all bindings, a successful site check and the correct origin', async t => {
  const { request, start, env, sent, provider } = fixture(t);
  for (const name of ['TURNSTILE_SITEKEY','TURNSTILE_SECRET','ADMIN_KEY','PEPPER','RESEND_API_KEY','DB']) {
    const old = env[name];
    delete env[name];
    assert.equal((await request('config')).body.email_available, false);
    assert.equal((await start()).status, 503);
    env[name] = old;
  }
  assert.equal((await request('verify/start', { email })).status, 400);
  assert.equal((await request('verify/start', { email }, { origin: 'https://other.example.org' })).status, 400);
  for (const [key, value] of [['success', false], ['hostname', 'other.example.org'], ['action', 'other']]) {
    const old = provider[key];
    provider[key] = value;
    assert.equal((await start()).status, 400);
    provider[key] = old;
  }
  env.EMAIL_MODE = 'allowlist';
  env.EMAIL_ALLOW = 'internal.example.org';
  assert.equal((await start()).status, 403);
  assert.equal(sent.length, 0);
});

test('failed delivery invalidates the code, retries are limited and a code works once', async t => {
  const { request, start, confirm, db, provider, sent } = fixture(t);
  provider.down = true;
  assert.equal((await start()).status, 502);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM email_codes').get().n, 0);
  provider.down = false;
  assert.equal((await start()).status, 200);
  assert.equal((await start()).status, 429);
  assert.equal(sent.length, 1);
  assert.equal((await confirm(sent[0].code + '1')).status, 400);
  const replies = await Promise.all([confirm(), confirm()]);
  assert.deepEqual(replies.map(r => r.status).sort(), [200, 400]);
  assert.equal((await confirm()).status, 400);
  assert.equal((await request('me')).body.verified, false);
});

test('expired and exhausted codes cannot create sessions', async t => {
  const { db, start, confirm, sent } = fixture(t);
  await start();
  db.exec('UPDATE email_codes SET expires_at = 1');
  assert.equal((await confirm()).status, 400);
  await start();
  const wrong = sent.at(-1).code === '000000' ? '111111' : '000000';
  for (let i=0; i<5; i++) assert.equal((await confirm(wrong)).status, 400);
  assert.equal((await confirm()).status, 400);
  assert.equal(db.prepare('SELECT attempts FROM email_codes').get().attempts, 5);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM sessions').get().n, 0);
});

test('reject private addresses, malformed links and invalid records before queueing', async t => {
  const { request, login, db } = fixture(t);
  const cookie = await login();
  const baseline = { type: 'new_term', proposal: 'A useful description of the new part.' };
  for (const invalid of [
    { proposal: 'Contact ' + email }, { evidence_url: 'https://example.org/?email=visitor%40example.org' },
    { evidence_url: 'https://user:pass@example.org' }, { evidence_url: 'not a link' },
    { type: 'rename' }, { term_id: 'not-an-id' }, { type: 'unknown' },
  ]) assert.equal((await request('proposals', { ...baseline, ...invalid }, cookie)).status, 400);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM proposals').get().n, 0);
  assert.equal((await request('proposals', { ...baseline, evidence_url: 'https://example.org/parts' }, cookie)).status, 200);
});

test('global and individual limits stop further mail and suggestions without rewriting capped counters', async t => {
  const { env, login, request, start, sent, db } = fixture(t);
  env.LIMIT_CODES_GLOBAL_DAY = '1';
  env.LIMIT_PROPOSALS_PER_EMAIL_DAY = '1';
  const cookie = await login();
  assert.equal((await start('another@example.org')).status, 429);
  assert.equal(sent.length, 1);
  assert.equal(db.prepare("SELECT n FROM rate WHERE k='code:all'").get().n, 1);
  const draft = { type: 'other', proposal: 'Clarify the category description.' };
  assert.equal((await request('proposals', draft, cookie)).status, 200);
  assert.equal((await request('proposals', draft, cookie)).status, 429);
  assert.equal(db.prepare("SELECT n FROM rate WHERE k LIKE 'prop:email:%'").get().n, 1);
});

test('queue, verification and session queries use indexed lookups at realistic sizes', async t => {
  const { env, queries, login, request, db, start, provider } = fixture(t);
  db.exec('BEGIN');
  for (let i=0; i<2000; i++) {
    db.prepare("INSERT INTO verified_emails VALUES (?,'example',1)").run(String(i));
    db.prepare("INSERT INTO sessions VALUES (?,?,1)").run(String(i), String(i));
    db.prepare("INSERT INTO email_codes VALUES (?, 'example', 1, 0)").run(String(i));
    db.prepare("INSERT INTO rate VALUES (?, 'day', 1)").run(String(i));
    db.prepare("INSERT INTO proposals (id,ref,type,proposal,status,created_at) VALUES (?, 'sample', 'other', 'test', 'filed', 1)").run(String(i));
  }
  db.exec('COMMIT; ANALYZE');
  const auth = await login();
  await request('proposals', { type: 'other', proposal: 'Check review queue.' }, auth);
  await request('admin/queue', null, {authorization: 'Bearer ' + env.ADMIN_KEY});
  await request('logout', {}, auth);
  provider.down = true;
  await start('another@example.org');
  const plans = [...queries].map(([sql,args]) => db.prepare('EXPLAIN QUERY PLAN ' + sql).all(...args).map(row=>row.detail).join(' '));
  assert.ok(plans.some(p=>p.includes('proposals_status')));
  assert.ok(plans.some(p=>p.includes('sqlite_autoindex_sessions') && p.includes('sqlite_autoindex_verified_emails')));
  assert.ok(plans.some(p=>p.includes('sqlite_autoindex_email_codes')));
  for (const plan of plans) assert.doesNotMatch(plan, /\bSCAN\b|TEMP B-TREE/);
});
