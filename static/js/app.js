/* Site-wide behaviour. Kept in a file (not inline) so the Content-Security-Policy can forbid inline scripts. */
document.addEventListener('click', function (e) {
  var t = e.target.closest('[data-toggle-nav]');
  if (t) {
    var nav = t.closest('.nav');
    if (nav) { t.setAttribute('aria-expanded', nav.classList.toggle('open') ? 'true' : 'false'); }
    return;
  }
  if (e.target.closest('[data-print]')) { window.print(); return; }
  var c = e.target.closest('[data-confirm]');
  if (c && !window.confirm(c.getAttribute('data-confirm'))) { e.preventDefault(); }
});
