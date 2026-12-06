/* Site frame: the compact header menu on narrow screens. Pages work without it:
   with no JavaScript the menu links stay visible under the logo. */
(() => {
  'use strict';
  const header = document.querySelector('.fr-header');
  const toggle = header?.querySelector('.menu-toggle');
  const menu = document.getElementById('site-menu');
  if (!toggle || !menu) return;
  const wide = matchMedia('(min-width: 75em)');

  function setOpen(open, returnFocus) {
    header.classList.toggle('menu-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    if (!open && returnFocus) toggle.focus();
  }

  toggle.addEventListener('click', () => setOpen(!header.classList.contains('menu-open')));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && header.classList.contains('menu-open')) setOpen(false, true);
  });
  document.addEventListener('click', event => {
    if (header.classList.contains('menu-open') && !header.contains(event.target)) setOpen(false);
  });
  // A link to a place on the same page (Get the data on /releases/) closes the menu too.
  menu.addEventListener('click', event => {
    if (event.target.closest('a') && header.classList.contains('menu-open')) setOpen(false);
  });
  menu.addEventListener('focusout', event => {
    if (!wide.matches && event.relatedTarget && !header.contains(event.relatedTarget)) setOpen(false);
  });
  wide.addEventListener('change', () => setOpen(false));
})();
