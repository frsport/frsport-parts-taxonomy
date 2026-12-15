/* Suggest-a-change widget. Served at /suggest.js, loaded on every page by contrib/widget/inject.py.
   - Adds a "Suggest a change" link to the header and a button on each term page (/t/FRS-T-####/).
   - On /suggest/ renders the form: verify email (6-digit code) -> proposal form.
   No cookies are set by this script; the session cookie is HttpOnly and set by the Worker. */
(function () {
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { if (k === 'text') e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]); });
    (kids || []).forEach(function (c) { e.appendChild(c); });
    return e;
  }
  function addLinks() {
    if (location.pathname.indexOf('/suggest') === 0) return;
    var TARGET = (location.pathname.match(/\/[tvb]\/(FRS-[TVB]-\d{4,})\/?/) || [])[1] || '';
    var TERM = TARGET.indexOf('FRS-T-') === 0 ? TARGET : '';
    var TERM_NAME = TARGET ? ((document.querySelector('h1') || {}).textContent || '') : '';
    function suggestUrl() {
      if (!TARGET) return '/suggest/';
      var kind = TARGET.indexOf('FRS-V-') === 0 ? '&kind=vehicle' : (TARGET.indexOf('FRS-B-') === 0 ? '&kind=brand' : '');
      return '/suggest/?term=' + encodeURIComponent(TARGET) + '&name=' + encodeURIComponent(TERM_NAME) + kind;
    }
    var nav = document.querySelector('header nav') || document.querySelector('header .w') || document.querySelector('header');
    if (nav && !nav.querySelector('a[href="/contribute/"], a[href="/suggest/"], #frs-suggest-nav')) {
      var a = el('a', { id: 'frs-suggest-nav', href: suggestUrl(), text: 'Suggest a change' });
      a.style.marginLeft = '14px';
      nav.appendChild(a);
    }
    var h1 = document.querySelector('h1');
    if (TARGET && h1 && !document.getElementById('frs-suggest-btn')) {
      var wrap = el('div', { id: 'frs-suggest-actions' });
      var b = el('a', { id: 'frs-suggest-btn', href: suggestUrl(), text: 'Suggest a change' });
      wrap.appendChild(b);
      if (TERM) {
        var missUrl = '/suggest/?term=' + encodeURIComponent(TERM) + '&name=' + encodeURIComponent(TERM_NAME) + '&kind=missing';
        var m = el('a', { id: 'frs-missing-btn', href: missUrl, text: 'Missing term' });
        m.title = 'Suggest a missing part type.';
        wrap.appendChild(m);
      }
      const heading = h1.closest('.detail-heading');
      if (heading) heading.appendChild(wrap);
      else h1.insertAdjacentElement('afterend', wrap);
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
    var target = document.getElementById('suggest-target');
    var id = params.get('term');
    if (target && /^FRS-[TVB]-\d{4,}$/.test(id)) target.textContent = 'Reference ID: ' + id;
    var msg = el('p', { id: 'frs-msg', role: 'status' });
    var step1 = el('div'), step2 = el('div');
    root.appendChild(msg); root.appendChild(step1); root.appendChild(step2);
    function say(t, bad) { msg.textContent = t || ''; msg.style.color = bad ? '#b00020' : '#1a6b2a'; }
    var inp = 'width:100%;max-width:560px;font-size:1rem;padding:10px;border:2px solid #e3e6ea;border-radius:8px;margin:4px 0 12px;display:block';
    function field(label, node) { var l = el('label', { text: label }); l.style.fontWeight = '600'; var w = el('div'); w.appendChild(l); node.style.cssText = inp; w.appendChild(node); return w; }
    function btn(text) { var b = el('button', { type: 'button', text: text }); b.style.cssText = 'padding:10px 18px;border:0;border-radius:8px;background:#d71920;color:#fff;font-weight:700;font-size:1rem;cursor:pointer'; return b; }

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
      [['new_term', 'New part term'], ['missing_term', 'Missing term (keep classifying)'], ['rename', 'Rename'], ['synonym', 'Synonym'], ['mapping_fix', 'Mapping fix (Shopify / Google)'], ['move', 'Move to another group'], ['vehicle', 'Vehicle (YMM / trim / chassis)'], ['brand', 'Canonical brand'], ['attribute', 'Product attribute / metafield'], ['part_vehicle_link', 'Car ↔ Part applicability link'], ['combined', 'Combined (part + vehicle + link)'], ['other', 'Other']]
        .forEach(function (o) { type.appendChild(el('option', { value: o[0], text: o[1] })); });
      var term = el('input', { type: 'text', placeholder: 'FRS-T-0001, FRS-V-0001, or FRS-B-0001 (optional for new)', value: params.get('term') || '' });
      var prop = el('textarea', { rows: '6', maxlength: '2000', placeholder: 'What should change across parts, vehicles, brands, attributes, or links?' });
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
      else if (params.get('kind') === 'vehicle') { type.value = 'vehicle'; }
      else if (params.get('kind') === 'brand') { type.value = 'brand'; }
      if (params.get('name')) step2.appendChild(el('p', { text: 'Target entry: ' + params.get('name') + (params.get('term') ? ' (' + params.get('term') + ')' : '') }));
      if (params.get('kind') === 'missing') {
        step2.appendChild(el('p', { text: 'Tell us the missing part name and how it differs from the closest match.' }));
      }
      step2.appendChild(field('Type', type)); step2.appendChild(field('Target or existing ID (part, vehicle, or brand)', term));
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
    fetch('/api/config').then(function (r) {
      // Static deployments use the GitHub links above without the optional gateway.
      if (r.status === 404 && target) return null;
      return r.json();
    }).then(function (c) {
      if (!c) return;
      cfg = c;
      return fetch('/api/me', { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (m) {
        if (m.verified) { say('Signed in as ' + m.email + '.'); showProposalStep(); } else showEmailStep();
      });
    }).catch(function () { say('The suggestion form is not available right now. You can open an issue on GitHub instead.', true); });
  }
  document.addEventListener('taxonomy:navigate', addLinks);
  function init() { addLinks(); form(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
