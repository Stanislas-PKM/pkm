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
      box.innerHTML = (window.I18N && window.I18N.blog) ? window.I18N.blog.mid : document.documentElement.lang === 'en'
        ? '<p><strong>Free diagnostic:</strong> 9 questions to find the leak that costs you the most. The 7 leaks guide is yours at the end.</p>' +
          '<a class="btn" href="/en/diagnostic/" data-zone="milieu-article">Take the diagnostic</a>'
        : '<p><strong>Diagnostic offert :</strong> 9 questions pour trouver la fuite qui te coûte le plus cher. Le guide des 7 fuites t\'est offert à la fin.</p>' +
          '<a class="btn" href="/diagnostic/" data-zone="milieu-article">Faire le diagnostic</a>';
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

