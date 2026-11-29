/* DA aérographe : cartes à jouer codées (<x-c c="Qs" s=".8">). */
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
})();
(function () {
  if (!document.body.classList.contains('da-accueil')) return;
  var nav = document.getElementById('nav');
  if (!nav) return;
  var f = function () { nav.classList.toggle('da-scroll', window.scrollY > 40); };
  window.addEventListener('scroll', f, { passive: true }); f();
})();
/* Accueil : une situation du diagnostic à jouer sur place */
(function () {
  var q = document.getElementById('da-q');
  if (!q) return;
  var res = q.querySelector('.da-q-res');
  q.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-s]');
    if (!b || b.disabled) return;
    q.querySelectorAll('button[data-s]').forEach(function (x) { x.disabled = true; x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
    var s = +b.getAttribute('data-s');
    res.innerHTML = (s
      ? '<strong>Fuite repérée : payer la river « pour voir »</strong>Contre la majorité des joueurs, ce call est l\'une des pertes les plus régulières d\'une session.'
      : '<strong>Bon réflexe</strong>Un joueur passif qui se réveille à la river a presque toujours la main.') +
      '<br><a href="/diagnostic/" data-zone="essai-accueil">Faire les 10 questions et voir ta fuite n°1</a>';
    res.hidden = false;
    if (window.gtag) gtag('event', 'essai_diagnostic', { reponse: s });
  });
})();
