(function () {
  // Barre fixe mobile : visible après le haut de page
  var bar = document.querySelector('.sticky-cta');
  if (bar) addEventListener('scroll', function () { bar.classList.toggle('on', scrollY > 500); }, { passive: true });

  // Encart guide au milieu de l'article (avant le 3e sous-titre)
  var art = document.querySelector('article.prose');
  if (art) {
    var h2 = art.querySelectorAll('h2');
    if (h2.length >= 4) {
      var box = document.createElement('aside');
      box.className = 'blog-mid';
      box.innerHTML = '<p><strong>Guide gratuit :</strong> les 7 fuites qui vident ta bankroll, en PDF de 12 pages.</p>' +
        '<a class="btn" href="/guide-7-fuites/" data-zone="milieu-article">Recevoir le guide</a>';
      h2[2].parentNode.insertBefore(box, h2[2]);
    }
  }

  // Mesure des clics (Google Analytics)
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || !window.gtag) return;
    var h = a.getAttribute('href'), name = null;
    if (h.indexOf('widget/bookings') > -1) name = 'clic_audit';
    else if (h.indexOf('/guide-7-fuites') > -1) name = 'clic_guide';
    else if (h.indexOf('/diagnostic') > -1) name = 'clic_diagnostic';
    else if (h.indexOf('youtube.com/@') > -1) name = 'clic_youtube';
    if (!name) return;
    var zone = a.getAttribute('data-zone') || (a.closest('.sticky-cta') ? 'barre-mobile' : a.closest('.nav') ? 'menu' : a.closest('.blog-cta') ? 'bloc-blog' : 'page');
    gtag('event', name, { zone: zone, page_type: art ? 'article' : 'blog', transport_type: 'beacon' });
  });
})();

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
