// Invitation au diagnostic, chargée par ui.js / blog.js après 45 s ou 60 % de défilement.
// Mobile : la barre fixe existante change de texte. Ordinateur : carte discrète en bas à droite, refermable.
(function () {
  try { if (localStorage.getItem('pkm_inv')) return; localStorage.setItem('pkm_inv', '1'); } catch (e) { return; }
  function ga(name, p) { if (window.gtag) gtag('event', name, p || {}); }
  var bar = document.querySelector('.sticky-cta'), link = bar && bar.querySelector('a');
  if (link && getComputedStyle(bar).display !== 'none') {
    link.textContent = 'Diagnostic gratuit : trouve ta fuite n°1';
    link.href = '/diagnostic/';
    link.setAttribute('data-zone', 'invitation-barre');
    ga('quiz_invite_vue', { format: 'barre' });
    return;
  }
  var css = document.createElement('style');
  css.textContent = '.quiz-invite{position:fixed;right:1.2rem;bottom:1.2rem;z-index:60;width:min(300px,calc(100vw - 2.4rem));padding:1.2rem 1.3rem 1.3rem;background:#141a15;border:1px solid rgba(200,165,95,.45);border-radius:14px;box-shadow:0 18px 50px rgba(0,0,0,.55);font-family:Inter,system-ui,sans-serif;transform:translateY(20px);opacity:0;transition:transform .35s ease,opacity .35s ease}' +
    '.quiz-invite.on{transform:none;opacity:1}' +
    '.quiz-invite .qi-eyebrow{margin:0 0 .4rem;color:#c8a55f;font-size:.72rem;font-weight:600;letter-spacing:.14em;text-transform:uppercase}' +
    '.quiz-invite .qi-title{margin:0 1.5rem .45rem 0;color:#f5f3ec;font-family:"Playfair Display",serif;font-size:1.25rem;line-height:1.25}' +
    '.quiz-invite .qi-text{margin:0 0 1rem;color:#c7ccc5;font-size:.92rem;line-height:1.5}' +
    '.quiz-invite a.qi-btn{display:block;padding:.75rem 1rem;border-radius:3px;background:#c8a55f;color:#14120c;font-weight:600;font-size:.76rem;letter-spacing:.12em;text-transform:uppercase;text-align:center;text-decoration:none}' +
    '.quiz-invite a.qi-btn:hover{background:#d4b273}' +
    '.quiz-invite .qi-x{position:absolute;top:.5rem;right:.6rem;width:2rem;height:2rem;background:none;border:0;color:#9aa49b;font-size:1.4rem;line-height:1;cursor:pointer}' +
    '.quiz-invite .qi-x:hover{color:#f5f3ec}' +
    '@media(prefers-reduced-motion:reduce){.quiz-invite{transition:none}}';
  document.head.appendChild(css);
  var box = document.createElement('aside');
  box.className = 'quiz-invite';
  box.setAttribute('aria-label', 'Diagnostic gratuit');
  box.innerHTML = '<button type="button" class="qi-x" aria-label="Fermer">×</button>' +
    '<p class="qi-eyebrow">Diagnostic gratuit · 2 minutes</p>' +
    '<p class="qi-title">Quelle fuite te coûte le plus cher ?</p>' +
    '<p class="qi-text">Dix questions, et ton résultat s\'affiche tout de suite, sans e-mail.</p>' +
    '<a class="qi-btn" href="/diagnostic/" data-zone="invitation-carte">Faire le diagnostic</a>';
  document.body.appendChild(box);
  requestAnimationFrame(function () { requestAnimationFrame(function () { box.classList.add('on'); }); });
  ga('quiz_invite_vue', { format: 'carte' });
  box.querySelector('.qi-x').addEventListener('click', function () { box.remove(); ga('quiz_invite_fermee'); });
})();
