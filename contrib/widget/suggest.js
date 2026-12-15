/* Suggest-a-change widget. Served at /suggest.js, loaded on every page by contrib/widget/inject.py.
   - Adds a "Suggest a change" link to the header and a button on each term page (/t/FRS-T-####/).
   - The email form loads separately on /suggest/.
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
    var TARGET = (location.pathname.match(/\/[tcvb]\/(FRS-[TCVB]-\d{4,})\/?/) || [])[1] || '';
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
  document.addEventListener('taxonomy:navigate', addLinks);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addLinks);
  else addLinks();
})();
