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

/* Services page: "Add to booking" buttons update the cart without reloading. Without JavaScript they still work as normal forms. */
(function () {
  'use strict';
  var root = document.querySelector('[data-sv-cart]');
  if (!root || !window.fetch) { return; }
  var bar = root.querySelector('[data-sv-bar]'), count = root.querySelector('[data-sv-count]'), label = root.querySelector('[data-sv-label]');

  function paintCard(form, inCart) {
    var card = form.closest('[data-sv-card]'), btn = form.querySelector('[data-cart-btn]'), txt = form.querySelector('[data-cart-label]');
    var tag = card ? card.querySelector('[data-sv-tag]') : null;
    form.action = inCart ? form.getAttribute('data-remove-url') : form.getAttribute('data-add-url');
    if (card) { card.classList.toggle('is-picked', inCart); }
    if (tag) { tag.hidden = !inCart; }
    if (txt) { txt.textContent = inCart ? 'Remove from booking' : 'Add to booking'; }
    if (btn) {
      btn.classList.toggle('btn-green', !inCart);
      btn.classList.toggle('btn-outline', inCart);
      btn.setAttribute('aria-pressed', inCart ? 'true' : 'false');
    }
  }
  function paintBar(n) {
    if (count) { count.textContent = n; }
    if (label) { label.textContent = n === 1 ? 'service in your booking' : 'services in your booking'; }
    if (bar) { bar.classList.toggle('is-on', n > 0); }
  }

  root.addEventListener('submit', function (e) {
    var form = e.target.closest ? e.target.closest('[data-cart-form]') : null;
    if (!form) { return; }
    e.preventDefault();
    var btn = form.querySelector('[data-cart-btn]');
    if (btn) { btn.disabled = true; }
    fetch(form.action, {
      method: 'POST', body: new FormData(form), credentials: 'same-origin',
      headers: { 'X-Requested-With': 'XMLHttpRequest' }
    }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
      .then(function (res) {
        if (!res.ok) { window.alert(res.data.error || 'Sorry, that could not be added. Please try again.'); return; }
        paintCard(form, res.data.in_cart);
        paintBar(res.data.count);
      })
      .catch(function () { form.submit(); })          /* network hiccup: fall back to a normal page submit */
      .then(function () { if (btn) { btn.disabled = false; } });
  });
})();

/* Services page: highlight the area you are reading in the sticky tab bar. */
(function () {
  var tabs = document.querySelectorAll('[data-sx-tab]');
  var cats = document.querySelectorAll('[data-sx-cat]');
  if (!tabs.length || !cats.length) { return; }
  function mark(id) {
    for (var i = 0; i < tabs.length; i++) {
      var on = tabs[i].getAttribute('data-sx-tab') === id;
      tabs[i].classList.toggle('is-active', on);
      if (on) { tabs[i].setAttribute('aria-current', 'true'); } else { tabs[i].removeAttribute('aria-current'); }
    }
  }
  function update() {
    var line = 190, current = null;                 /* just below the header and the tab bar */
    for (var i = 0; i < cats.length; i++) {
      var r = cats[i].getBoundingClientRect();
      if (r.top <= line && r.bottom > line) { current = cats[i].id; }
    }
    mark(current);
    if (current) {                                   /* keep the active tab visible on phones */
      var t = document.querySelector('[data-sx-tab="' + current + '"]');
      var box = t && t.parentNode;
      if (box && box.scrollWidth > box.clientWidth) {
        box.scrollLeft = Math.max(0, t.offsetLeft - 24);
      }
    }
  }
  var ticking = false;
  window.addEventListener('scroll', function () {
    if (ticking) { return; }
    ticking = true;
    window.requestAnimationFrame(function () { ticking = false; update(); });
  }, { passive: true });
  update();
})();

/* Login / sign-up forms: "Show" button on password fields. */
(function () {
  'use strict';
  var inputs = document.querySelectorAll('.au-form input[type="password"]');
  for (var i = 0; i < inputs.length; i++) {
    (function (input) {
      var wrap = document.createElement('div');
      wrap.className = 'au-pw';
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'au-pw-btn';
      btn.textContent = 'Show';
      btn.setAttribute('aria-label', 'Show password');
      btn.addEventListener('click', function () {
        var show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.textContent = show ? 'Hide' : 'Show';
        btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
      });
      wrap.appendChild(btn);
    })(inputs[i]);
  }
})();
