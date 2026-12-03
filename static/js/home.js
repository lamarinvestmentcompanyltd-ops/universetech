/* Home page behaviour: hero image slider + scroll reveal.
   Lives in its own file because the Content-Security-Policy forbids inline scripts. */
(function () {
  'use strict';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- hero slider ---------- */
  function initSlider(box) {
    var slides = box.querySelectorAll('.hs');
    var dotsBox = box.querySelector('[data-slider-dots]');
    if (slides.length < 2 || !dotsBox) { return; }
    var DELAY = 6000, cur = 0, timer = null, dots = [], startX = null;

    function mark(n) {
      dots.forEach(function (d) { d.classList.remove('is-active'); d.removeAttribute('aria-current'); });
      void dotsBox.offsetWidth;                       // restart the progress-bar animation
      dots[n].classList.add('is-active');
      dots[n].setAttribute('aria-current', 'true');
    }
    function go(n) {
      slides[cur].classList.remove('is-active');
      cur = (n + slides.length) % slides.length;
      slides[cur].classList.add('is-active');
      mark(cur);
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    function start() { stop(); if (!reduce) { timer = setInterval(function () { go(cur + 1); }, DELAY); } }
    function restart() { mark(cur); start(); }

    for (var i = 0; i < slides.length; i++) {
      (function (n) {
        var b = document.createElement('button');
        b.type = 'button';
        b.setAttribute('aria-label', 'Show slide ' + (n + 1));
        b.addEventListener('click', function () { go(n); start(); });
        dotsBox.appendChild(b);
        dots.push(b);
      })(i);
    }
    var prevBtn = box.querySelector('[data-prev]'), nextBtn = box.querySelector('[data-next]');
    if (prevBtn) { prevBtn.addEventListener('click', function () { go(cur - 1); start(); }); }
    if (nextBtn) { nextBtn.addEventListener('click', function () { go(cur + 1); start(); }); }
    mark(0);
    start();

    box.addEventListener('mouseenter', stop);
    box.addEventListener('mouseleave', restart);
    box.addEventListener('focusin', stop);
    box.addEventListener('focusout', restart);
    document.addEventListener('visibilitychange', function () { if (document.hidden) { stop(); } else { restart(); } });
    box.addEventListener('touchstart', function (e) { startX = e.touches[0].clientX; }, { passive: true });
    box.addEventListener('touchend', function (e) {
      if (startX === null) { return; }
      var dx = e.changedTouches[0].clientX - startX;
      startX = null;
      if (Math.abs(dx) > 40) { go(cur + (dx < 0 ? 1 : -1)); start(); }
    }, { passive: true });
  }
  var sliderBox = document.querySelector('[data-slider]');
  if (sliderBox) { initSlider(sliderBox); }

  /* ---------- scroll reveal ---------- */
  /* Only elements that start below the fold are hidden, so nothing flashes on load
     and, if JavaScript fails, the page is simply fully visible. */
  if (!reduce && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) { return; }
        var el = e.target;
        io.unobserve(el);
        el.classList.add('is-in');
        setTimeout(function () {                       // hand hover effects back to the normal CSS
          el.classList.remove('rv', 'is-in');
        }, 1300);
      });
    }, { threshold: 0.12 });
    var vh = window.innerHeight || document.documentElement.clientHeight;
    document.querySelectorAll('[data-reveal]').forEach(function (el) {
      if (el.getBoundingClientRect().top > vh * 0.92) {
        el.classList.add('rv');
        io.observe(el);
      }
    });
  }

  /* ---------- nav: transparent over the hero, solid navy once you scroll ---------- */
  var nav = document.querySelector('.home-page .nav');
  if (nav) {
    var setNav = function () { nav.classList.toggle('at-top', window.scrollY < 30); };
    setNav();
    window.addEventListener('scroll', setNav, { passive: true });
  }
})();
