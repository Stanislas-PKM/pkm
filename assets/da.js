/* DA aérographe : cartes à jouer codées (<x-c c="Qs" s=".8">) et coup du soir de l'accueil. */
(function () {
  var SU = { s: '♠', h: '♥', d: '♦', c: '♣' };
  document.querySelectorAll('x-c').forEach(function (el) {
    var c = el.getAttribute('c'), s = +(el.getAttribute('s') || 1);
    var rk = c[0] === 'T' ? '10' : c[0], su = c[1], red = su === 'h' || su === 'd';
    var n = document.createElement('span');
    n.className = 'pc' + (red ? ' r' : '');
    n.style.setProperty('--s', s);
    n.setAttribute('aria-label', rk + ' ' + { s: 'pique', h: 'cœur', d: 'carreau', c: 'trèfle' }[su]);
    n.innerHTML = '<span class="rk">' + rk + '</span><span class="su">' + SU[su] + '</span>';
    el.replaceWith(n);
  });
  var v = document.getElementById('da-verdict');
  document.querySelectorAll('.da-choix button').forEach(function (b) {
    b.addEventListener('click', function () {
      if (v) v.classList.add('on');
      if (window.gtag) gtag('event', 'spot_reponse', { choix: b.getAttribute('data-choix') });
    });
  });
})();
(function () {
  if (!document.body.classList.contains('da-accueil')) return;
  var nav = document.getElementById('nav');
  if (!nav) return;
  var f = function () { nav.classList.toggle('da-scroll', window.scrollY > 40); };
  window.addEventListener('scroll', f, { passive: true }); f();
})();
