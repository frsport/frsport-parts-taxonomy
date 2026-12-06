/* Suggest-a-change widget. Served at /suggest.js, loaded on every page by contrib/widget/inject.py.
   - Adds a "Suggest a change" link to the header and a button on each term page (/t/FRS-T-####/).
   - On /suggest/ renders the form: verify email (6-digit code) -> proposal form.
   No cookies are set by this script; the session cookie is HttpOnly and set by the Worker. */
(function () {
  var TERM = (location.pathname.match(/\/t\/(FRS-T-\d{4,})\/?/) || [])[1] || '';
  var TERM_NAME = TERM ? ((document.querySelector('h1') || {}).textContent || '') : '';
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { if (k === 'text') e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]); });
    (kids || []).forEach(function (c) { e.appendChild(c); });
    return e;
  }
  function suggestUrl() {
    return '/suggest/' + (TERM ? '?term=' + encodeURIComponent(TERM) + '&name=' + encodeURIComponent(TERM_NAME) : '');
  }
  function addLinks() {
    if (location.pathname.indexOf('/suggest') === 0) return;
    var nav = document.querySelector('header nav') || document.querySelector('header .w') || document.querySelector('header');
    // The site header already links to /suggest/; only add a link to older pages without one.
    if (nav && !document.getElementById('frs-suggest-nav') && !nav.querySelector('a[href^="/suggest"]')) {
      var a = el('a', { id: 'frs-suggest-nav', href: suggestUrl(), text: 'Suggest a change' });
      a.style.marginLeft = '14px';
      nav.appendChild(a);
    }
    var h1 = document.querySelector('h1');
    // Term pages built by scripts/explorer_details.py already carry these links (.detail-feedback).
    if (TERM && h1 && !document.getElementById('frs-suggest-btn') && !document.querySelector('.detail-feedback')) {
      var wrap = el('div', { id: 'frs-suggest-actions' });
      wrap.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 14px';
      var b = el('a', { id: 'frs-suggest-btn', href: suggestUrl(), text: 'Suggest a change / report an issue' });
      b.style.cssText = 'display:inline-block;padding:8px 14px;border:2px solid #d71920;border-radius:8px;font-weight:600;color:#d71920;text-decoration:none';
      var missUrl = '/suggest/?term=' + encodeURIComponent(TERM) + '&name=' + encodeURIComponent(TERM_NAME) + '&kind=missing';
      var m = el('a', { id: 'frs-missing-btn', href: missUrl, text: 'Missing term' });
      m.style.cssText = 'display:inline-block;padding:8px 14px;border:2px solid #1a1a1a;border-radius:8px;font-weight:600;color:#1a1a1a;text-decoration:none';
      m.title = 'Keep going: park this product on this closest term and tell us the name you need.';
      wrap.appendChild(b); wrap.appendChild(m);
      h1.insertAdjacentElement('afterend', wrap);
    }
  }
  function api(path, body) {
    return fetch(path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), credentials: 'same-origin' })
      .then(function (r) { return r.json().then(function (j) { j._status = r.status; return j; }); });
  }
  function form() {
    var root = document.getElementById('frs-suggest');
    if (!root) return;
    var params = new URLSearchParams(location.search);
    // The page may ship the fallback note in #frs-msg, hidden while aria-busy is set, so nothing moves
    // when the API is unavailable.
    var msg = document.getElementById('frs-msg');
    if (!msg) { msg = el('p', { id: 'frs-msg', role: 'status', 'class': 'frs-msg' }); root.appendChild(msg); }
    var step1 = el('div'), step2 = el('div');
    root.appendChild(step1); root.appendChild(step2);
    function ready() { root.removeAttribute('aria-busy'); }
    // kind: 'error', 'ok' or 'note' (styled in /assets/content.css)
    function say(t, bad, kind) { msg.textContent = t || ''; msg.className = 'frs-msg is-' + (kind || (bad ? 'error' : 'ok')); }
    var fieldCount = 0;
    function field(label, node) {
      var id = 'frs-field-' + (++fieldCount);
      node.id = id;
      var l = el('label', { text: label, 'for': id }); var w = el('div', { 'class': 'frs-field' });
      w.appendChild(l); w.appendChild(node); return w;
    }
    function btn(text) { return el('button', { type: 'button', text: text, 'class': 'frs-btn' }); }

    var cfg = { turnstile_sitekey: null };
    var tsToken = '';
    function showEmailStep() {
      step1.innerHTML = ''; step2.innerHTML = '';
      var email = el('input', { type: 'email', autocomplete: 'email', placeholder: 'you@example.com' });
      var send = btn('Email me a 6-digit code');
      var tsBox = el('div', { id: 'frs-ts' });
      step1.appendChild(el('p', { text: 'Verify your email once so we can limit spam. We never show it publicly and never put it on GitHub.' }));
      step1.appendChild(field('Your email', email)); step1.appendChild(tsBox); step1.appendChild(send);
      if (cfg.turnstile_sitekey) {
        var s = el('script', { src: 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit', async: '', defer: '' });
        s.onload = function () { window.turnstile.render(tsBox, { sitekey: cfg.turnstile_sitekey, callback: function (t) { tsToken = t; } }); };
        document.head.appendChild(s);
      }
      send.onclick = function () {
        say('Sending…');
        api('/api/verify/start', { email: email.value, turnstile: tsToken }).then(function (r) {
          if (!r.ok) return say(r.error || 'Could not send the code.', true);
          say('We sent a code to ' + email.value + '. It expires in 10 minutes.');
          showCodeStep(email.value);
        }).catch(function () { say('Network error. Try again.', true); });
      };
    }
    function showCodeStep(emailVal) {
      step1.innerHTML = '';
      var code = el('input', { type: 'text', inputmode: 'numeric', maxlength: '6', autocomplete: 'one-time-code', placeholder: '123456' });
      var go = btn('Verify');
      step1.appendChild(field('6-digit code', code)); step1.appendChild(go);
      go.onclick = function () {
        api('/api/verify/confirm', { email: emailVal, code: code.value }).then(function (r) {
          if (!r.ok) return say(r.error || 'That did not work.', true);
          say('Email verified.'); step1.innerHTML = ''; showProposalStep();
        }).catch(function () { say('Network error. Try again.', true); });
      };
    }
    function showProposalStep() {
      step2.innerHTML = '';
      var type = el('select');
      [['new_term', 'New term'], ['missing_term', 'Missing term (keep classifying)'], ['rename', 'Rename'], ['synonym', 'Synonym'], ['mapping_fix', 'Mapping fix (Shopify / Google)'], ['move', 'Move to another group'], ['other', 'Other']]
        .forEach(function (o) { type.appendChild(el('option', { value: o[0], text: o[1] })); });
      var term = el('input', { type: 'text', placeholder: 'FRS-T-0001 (leave empty for a new term)', value: params.get('term') || '' });
      var prop = el('textarea', { rows: '6', maxlength: '2000', placeholder: 'What should change, and what do shoppers or mechanics actually call this part?' });
      var ev = el('input', { type: 'url', placeholder: 'https://… (a page that shows the name in use)' });
      var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off' }); hp.style.cssText = 'position:absolute;left:-9999px';
      var send = btn('Send suggestion');
      var proposed = el('input', { type: 'text', maxlength: '80', placeholder: 'The name a shopper or mechanic would use' });
      var ptitle = el('input', { type: 'text', maxlength: '200', placeholder: 'Product title (so we can retag it later)' });
      var psku = el('input', { type: 'text', maxlength: '80', placeholder: 'SKU or product id' });
      var missingBox = el('div', { id: 'frs-missing-fields' });
      function isMissing() { return type.value === 'missing_term'; }
      function syncMissing() {
        missingBox.style.display = isMissing() ? 'block' : 'none';
        if (isMissing()) {
          prop.placeholder = 'Optional notes. You can keep classifying under the closest term above.';
        }
      }
      type.addEventListener('change', syncMissing);
      if (params.get('kind') === 'missing') { type.value = 'missing_term'; }
      if (params.get('name')) step2.appendChild(el('p', { text: 'Closest term: ' + params.get('name') + (params.get('term') ? ' (' + params.get('term') + ')' : '') }));
      if (params.get('kind') === 'missing') {
        step2.appendChild(el('p', { text: 'Keep going. Tag the product with this closest term for now, tell us the name you need, and we will add the term and list the product for retagging.' }));
      }
      step2.appendChild(field('Type', type)); step2.appendChild(field('Closest or existing term id', term));
      missingBox.appendChild(field('Proposed part name', proposed));
      missingBox.appendChild(field('Product title', ptitle));
      missingBox.appendChild(field('Product SKU', psku));
      step2.appendChild(missingBox);
      step2.appendChild(field('Your suggestion', prop));
      step2.appendChild(field('Source or evidence link (recommended)', ev)); step2.appendChild(hp); step2.appendChild(send);
      step2.appendChild(el('p', { text: 'Do not paste licensed catalog data. An automated panel reviews every suggestion; a maintainer approves anything that goes live.' }));
      syncMissing();
      send.onclick = function () {
        say('Sending…');
        var body = { type: type.value, term_id: term.value, proposal: prop.value, evidence_url: ev.value, website: hp.value,
          proposed_name: proposed.value, product_title: ptitle.value, product_sku: psku.value };
        api('/api/proposals', body).then(function (r) {
          if (r._status === 401) { say('Please verify your email again.', true); return showEmailStep(); }
          if (!r.ok) return say(r.error || 'Could not send.', true);
          step2.innerHTML = '';
          say(r.issue_url ? 'Thank you! Your suggestion is filed. You can keep classifying under the closest term.' : 'Thank you! You can keep classifying under the closest term. We will add the missing name and list the product for retagging.');
          if (r.issue_url) { var a = el('a', { href: r.issue_url, text: r.issue_url }); step2.appendChild(a); }
        }).catch(function () { say('Network error. Try again.', true); });
      };
    }
    fetch('/api/config').then(function (r) { return r.json(); }).then(function (c) { cfg = c; return fetch('/api/me', { credentials: 'same-origin' }); })
      .then(function (r) { return r.json(); }).then(function (m) {
        say('');
        if (m.verified) { say('Signed in as ' + m.email + '.'); showProposalStep(); } else showEmailStep();
        ready();
      }).catch(function () { say('The online form is not available right now. Use one of the GitHub links below instead.', false, 'note'); ready(); });
  }
  function init() { addLinks(); form(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
