(function () {
  // Vidéos YouTube : vignette cliquable, l'iframe ne se charge qu'au clic
  document.querySelectorAll('iframe[src*="youtube.com/embed/"]').forEach(function (f) {
    var m = f.src.match(/embed\/([\w-]{6,})/); if (!m) return;
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'yt-facade';
    b.style.backgroundImage = 'url(https://i.ytimg.com/vi/' + m[1] + '/hqdefault.jpg)';
    b.setAttribute('aria-label', 'Lire la vidéo : ' + (f.title || ''));
    b.addEventListener('click', function () {
      if (window.gtag) gtag('event', 'lecture_video', { video_id: m[1], video_title: f.title || '' });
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

// Zoom des captures (page Témoignages)
(function () {
  document.addEventListener('click', function (e) {
    var img = e.target.closest && e.target.closest('.proof img');
    if (!img) return;
    var box = document.createElement('div');
    box.className = 'lightbox'; box.setAttribute('role', 'dialog');
    var big = document.createElement('img');
    big.alt = img.alt; big.src = img.src.replace(/sz=w\d+/, 'sz=w1600');
    var x = document.createElement('button'); x.type = 'button'; x.setAttribute('aria-label', 'Fermer'); x.textContent = '×';
    box.appendChild(big); box.appendChild(x);
    function close() { box.remove(); document.removeEventListener('keydown', onKey); }
    function onKey(ev) { if (ev.key === 'Escape') close(); }
    box.addEventListener('click', close); document.addEventListener('keydown', onKey);
    document.body.appendChild(box);
  });
})();

// Mesure des clics (Google Analytics)
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('a[href]');
  if (!a || !window.gtag) return;
  var h = a.getAttribute('href'), name = null;
  if (h.indexOf('widget/bookings') > -1) name = 'clic_audit';
  else if (h.indexOf('guide-7-fuites') > -1) name = 'clic_guide';
  else if (h.indexOf('/diagnostic') > -1) name = 'clic_diagnostic';
  else if (h.indexOf('youtube.com/@') > -1) name = 'clic_youtube';
  if (!name) return;
  var zone = a.getAttribute('data-zone') || a.closest('.quiz-box') ? (a.getAttribute('data-zone') || 'diagnostic') : a.closest('.sticky-cta') ? 'barre-mobile' : a.closest('.nav') ? 'menu' : a.closest('.hero-split, .hero') ? 'hero' : a.closest('.guide-band') ? 'bandeau-guide' : a.closest('.cta-band') ? 'bloc-appel' : a.closest('footer') ? 'pied' : 'page';
  gtag('event', name, { zone: zone, page_type: 'site', transport_type: 'beacon' });
});

// Invitation au diagnostic : après 45 s ou 60 % de défilement, une seule fois par visiteur
(function () {
  if (/^\/(diagnostic|guide-7-fuites|quizz|cgv|mentions-legales)\//.test(location.pathname)) return;
  try { if (localStorage.getItem('pkm_inv')) return; } catch (e) { return; }
  var done = false;
  function go() {
    if (done) return; done = true;
    removeEventListener('scroll', onScroll);
    var s = document.createElement('script'); s.src = '/assets/invite.js?v=1'; document.body.appendChild(s);
  }
  function onScroll() { var h = document.documentElement; if (scrollY / Math.max(1, h.scrollHeight - innerHeight) > .6) go(); }
  addEventListener('scroll', onScroll, { passive: true });
  setTimeout(go, 45000);
})();
/* FAQ : une seule réponse ouverte à la fois (moins de défilement), et la question reste visible */
(function () {
  document.querySelectorAll('.faq').forEach(function (faq) {
    var items = faq.querySelectorAll('details');
    items.forEach(function (d) {
      d.addEventListener('toggle', function () {
        if (!d.open) return;
        items.forEach(function (o) { if (o !== d) o.open = false; });
        var r = d.getBoundingClientRect();
        if (r.top < 70) d.scrollIntoView({ block: 'start', behavior: 'smooth' });
      });
    });
  });
})();
