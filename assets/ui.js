(function () {
  // Vidéos YouTube : vignette cliquable, l'iframe ne se charge qu'au clic
  document.querySelectorAll('iframe[src*="youtube.com/embed/"]').forEach(function (f) {
    var m = f.src.match(/embed\/([\w-]{6,})/); if (!m) return;
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'yt-facade';
    b.style.backgroundImage = 'url(https://i.ytimg.com/vi/' + m[1] + '/hqdefault.jpg)';
    b.setAttribute('aria-label', 'Lire la vidéo : ' + (f.title || ''));
    b.addEventListener('click', function () {
      f.src = f.src + (f.src.indexOf('?') < 0 ? '?' : '&') + 'autoplay=1';
      f.removeAttribute('loading'); b.replaceWith(f);
    });
    f.replaceWith(b);
  });
  // Apparition douce des sections
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: .12 });
    document.querySelectorAll('main .section, .guide-band').forEach(function (s) { s.classList.add('reveal'); io.observe(s); });
  }
  // Barre fixe mobile : visible après le haut de page
  var bar = document.querySelector('.sticky-cta');
  if (bar) addEventListener('scroll', function () { bar.classList.toggle('on', scrollY > 500); }, { passive: true });
})();
