// スクロールで要素を静かに出す。読み込めなくても内容はそのまま見える。
(function () {
  if (!('IntersectionObserver' in window)) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var root = document.documentElement;
  var items = document.querySelectorAll('[data-reveal]');
  var seen = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('in');
      seen.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  root.classList.add('js');
  items.forEach(function (el) { seen.observe(el); });
})();
