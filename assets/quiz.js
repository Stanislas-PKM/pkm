// Diagnostic « Quelle fuite te coûte le plus cher ? » : 3 questions de profil + 1 situation par fuite.
// Le résultat s'affiche sans contact ; le formulaire débloque le classement, le guide et la réservation de l'audit (agenda intégré).
(function () {
  var ENDPOINT = 'https://harness.vincentcoach.com/pkm-lead-relay/lead';
  var BOOK = 'https://api.leadconnectorhq.com/widget/bookings/r1-vincent';
  var box = document.getElementById('quiz');
  if (!box) return;

  var PROFILE = [
    { key: 'play', q: 'Tu joues surtout…', a: [['live', 'En live'], ['online', 'Online'], ['mixte', 'Les deux']] },
    { key: 'format', q: 'Ton format…', a: [['cash', 'Cash game'], ['tournois', 'Tournois (MTT)'], ['spin', 'Spins'], ['mixte', 'Plusieurs formats']] },
    { key: 'goal', q: 'Ton objectif au poker…', a: [['plaisir', 'Me faire plaisir sans perdre'], ['complement', 'Un complément de revenu régulier'], ['vivre', 'En vivre']] }
  ];
  // Une situation par fuite ; réponses dans l'ordre 2 points (fuite nette), 1, 0 (solide)
  var LEAKS = [
    { t: 'Jouer le préflop live comme en ligne', live: true,
      q: 'Trois joueurs ont limpé devant toi et tu as une bonne main. Tu relances…',
      a: ['À ma taille habituelle', 'Un peu plus gros, au feeling', 'Plus gros à chaque limper, pour jouer le flop à deux'],
      why: 'En live, les joueurs limpent et payent pour voir. Avec une relance à taille fixe, quatre joueurs suivent et tu joues ta main en pot multiway, hors de contrôle.',
      fix: 'Compte les limpers avant de relancer et adapte ta taille : l\'objectif est de jouer le flop à deux, avec l\'initiative.' },
    { t: 'Jouer sans rien noter', live: true,
      q: 'Pendant les mains où tu ne joues pas, tu…',
      a: ['Regardes ton téléphone', 'Suis le coup sans rien noter', 'Observes et notes chaque joueur'],
      why: 'En live, tu n\'as ni HUD ni statistiques. Tout ce que tu sais de tes adversaires, c\'est ce que tu observes.',
      fix: 'Numérote les sièges et note une ligne par joueur : ce qu\'il joue, ses sizings, ses showdowns.' },
    { t: 'Jouer tout le monde pareil', skip: true, // question retirée (30/11) : fuite non évaluée, vue pendant l'audit
      q: 'Le joueur assis à ta gauche, c\'est quel type de joueur ?',
      a: ['Aucune idée', 'Une vague idée', 'Je le sais et j\'adapte mon jeu'],
      why: 'La même main se joue de trois façons différentes selon qui est en face. Sans lecture de tes adversaires, tu laisses l\'essentiel sur la table.',
      fix: 'Repère le profil de chaque joueur dans les 30 premières minutes. À une table de 1/2, environ 60 % des joueurs sont passifs et honnêtes.' },
    { t: 'Décider à l\'instinct',
      q: 'Quand tu mises, tu sais pourquoi ?',
      a: ['Souvent à l\'instinct', 'Ça dépend des coups', 'Je me pose toujours les mêmes questions, dans le même ordre'],
      why: 'Sans plan, chaque spot devient une improvisation. Et sous la pression, l\'improvisation tourne à l\'erreur.',
      fix: 'À chaque flop où tu n\'es pas dans le coup, pose-toi une seule question : ce flop aide qui ? Celui qui a relancé, ou celui qui a payé ?' },
    { t: 'Payer la river « pour voir »',
      q: 'Un joueur passif mise gros à la river et tu as une main moyenne.',
      a: ['Je paye, il peut bluffer', 'J\'hésite, et je paye souvent', 'Je me couche'],
      why: 'Contre la majorité des joueurs, ce call « parce qu\'il peut bluffer » est l\'une des pertes les plus régulières d\'une session.',
      fix: 'Un joueur passif qui se réveille à la river a presque toujours la main : tes mains moyennes se couchent. Garde tes calls pour les joueurs agressifs.' },
    { t: 'Rester à la table pour se refaire',
      q: 'Tu viens de perdre un gros coup.',
      a: ['Je reste pour me refaire', 'Je continue, mais je sens que je joue moins bien', 'J\'ai une perte maximale fixée : je fais une pause ou je pars'],
      why: 'La plupart des joueurs ne perdent pas leur argent à froid. Ils le perdent pendant les deux heures qui suivent un gros coup perdu.',
      fix: 'Fixe ta perte maximale et ton heure de fin avant de t\'asseoir. Au premier signal de tilt, lève-toi 10 minutes.' },
    { t: 'Une bankroll sans règles',
      q: 'Ta bankroll…',
      a: ['Je ne sais pas combien de caves j\'ai', 'J\'ai une idée, mais pas de règles', 'J\'ai des règles écrites pour monter et descendre'],
      why: 'Tu peux avoir assez d\'argent pour jouer, et pas assez pour tenir. Sans règles, une mauvaise série suffit à te sortir du jeu.',
      fix: 'Compte tes caves : 30 à ta limite si tu as un salaire, 50 pour en vivre. Et écris à froid tes règles pour monter et descendre.' }
  ];
  var PRIORITY = [5, 6, 0, 1, 2, 3, 4]; // à égalité : fuites 06 et 07 d'abord, puis l'ordre du guide

  var st = { profile: {}, scores: [null, null, null, null, null, null, null], step: 0, started: false };
  function ga(name, p) { if (window.gtag) gtag('event', name, p || {}); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function num(i) { return '0' + (i + 1); }

  // Liste des étapes : le profil, puis les fuites (un joueur 100 % online saute les deux questions propres au live)
  function steps() {
    var l = PROFILE.map(function (p, i) { return { type: 'p', i: i }; });
    LEAKS.forEach(function (k, i) { if (!k.skip && !(k.live && st.profile.play === 'online')) l.push({ type: 'l', i: i }); });
    return l;
  }

  // Ordre d'affichage des réponses (index dans a) : la bonne réponse (index 2) change de place
  var ORDER = [[0, 2, 1], [2, 0, 1], [0, 1, 2], [1, 0, 2], [2, 1, 0], [0, 2, 1], [2, 0, 1]];

  function showQuestion() {
    var all = steps(), s = all[st.step], q, opts, ord = null;
    if (s.type === 'p') { q = PROFILE[s.i]; opts = q.a.map(function (o) { return o[1]; }); }
    else { q = LEAKS[s.i]; ord = ORDER[s.i] || [0, 1, 2]; opts = ord.map(function (k) { return q.a[k]; }); }
    box.innerHTML =
      '<div class="quiz-bar" role="progressbar" aria-valuemin="0" aria-valuemax="' + all.length + '" aria-valuenow="' + st.step + '"><i style="width:' + Math.round(st.step / all.length * 100) + '%"></i></div>' +
      '<p class="quiz-count">Question ' + (st.step + 1) + ' sur ' + all.length + '</p>' +
      '<h2 class="quiz-q" tabindex="-1">' + esc(q.q) + '</h2>' +
      '<div class="quiz-opts">' + opts.map(function (o, i) { return '<button type="button" class="quiz-opt" data-i="' + (ord ? ord[i] : i) + '">' + esc(o) + '</button>'; }).join('') + '</div>' +
      (st.step > 0 ? '<button type="button" class="quiz-back">← Question précédente</button>' : '');
    if (st.started) box.querySelector('.quiz-q').focus({ preventScroll: true });
  }

  function answer(i) {
    var s = steps()[st.step];
    if (!st.started) { st.started = true; ga('quiz_debut'); }
    if (s.type === 'p') {
      st.profile[PROFILE[s.i].key] = PROFILE[s.i].a[i][0];
      if (st.profile.play === 'online') { st.scores[0] = null; st.scores[1] = null; }
    } else st.scores[s.i] = 2 - i;
    st.step++;
    if (st.step >= steps().length) showResult(); else showQuestion();
  }

  function topLeak() {
    var best = -1, max = 0;
    PRIORITY.forEach(function (i) { if (st.scores[i] != null && st.scores[i] > max) { max = st.scores[i]; best = i; } });
    return best; // -1 : aucune fuite déclarée
  }
  
  function showResult() {
    var top = topLeak();
    st.top = top;
    ga('quiz_fin', { fuite: top < 0 ? 'aucune' : num(top) });
    try { localStorage.setItem('pkm_inv', '1'); } catch (e) {}
    var head = top < 0
      ? '<p class="eyebrow">Ton résultat</p><h2 class="quiz-q" tabindex="-1">Bonne base : aucune fuite évidente</h2>' +
        '<p>Tes réponses sont celles d\'un joueur qui a déjà un cadre. Ton prochain cap se joue sur la précision : la lecture des profils et une méthode de raisonnement, toujours la même, à chaque décision.</p>' +
        '<div class="quiz-fix"><strong>À faire dès ta prochaine session</strong><p>' + esc(LEAKS[3].fix) + '</p></div>'
      : '<p class="eyebrow">Ta fuite n°1</p><h2 class="quiz-q" tabindex="-1">' + esc(LEAKS[top].t) + '</h2>' +
        '<p>' + esc(LEAKS[top].why) + '</p>' +
        '<div class="quiz-fix"><strong>À faire dès ta prochaine session</strong><p>' + esc(LEAKS[top].fix) + '</p></div>';
    box.innerHTML = head +
      '<hr class="sep">' +
      '<div id="quiz-gate">' +
      '<h3>Reçois ton classement complet des 7 fuites</h3>' +
      '<p class="muted-s">Tes 7 fuites classées par priorité, le guide PDF de 12 pages, et un créneau pour ton audit offert avec Vincent.</p>' +
      '<form id="quiz-form" novalidate>' +
      '<label>Prénom<input type="text" name="first_name" autocomplete="given-name" required></label>' +
      '<label>E-mail<input type="email" name="email" autocomplete="email" required></label>' +
      '<label>Téléphone <span class="opt">(pour te joindre si tu réserves ton appel)</span><input type="tel" name="phone" autocomplete="tel" required></label>' +
      '<label class="check"><input type="checkbox" name="consent" required><span>J\'accepte que Vincent Coach Poker me contacte par e-mail et par téléphone au sujet du poker. Je peux me désinscrire à tout moment (<a href="/mentions-legales/">mentions légales</a>).</span></label>' +
      '<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">' +
      '<p class="form-error" id="quiz-error" role="alert" hidden></p>' +
      '<button class="btn" type="submit" id="quiz-submit">Voir mon classement complet</button>' +
      '</form>' +
      '<button type="button" class="quiz-back" data-restart>Refaire le diagnostic</button>' +
      '</div>';
    box.querySelector('.quiz-q').focus({ preventScroll: true });
    box.scrollIntoView({ block: 'start', behavior: 'smooth' });
  }

  function ranking() {
    var order = PRIORITY.slice().sort(function (a, b) {
      var sa = st.scores[a] == null ? -1 : st.scores[a], sb = st.scores[b] == null ? -1 : st.scores[b];
      return sb - sa || PRIORITY.indexOf(a) - PRIORITY.indexOf(b);
    });
    var lab = { 2: ['hi', 'Prioritaire'], 1: ['mid', 'À surveiller'], 0: ['ok', 'Solide'] };
    return '<ol class="quiz-rank">' + order.map(function (i) {
      var s = st.scores[i], l = s == null ? ['na', LEAKS[i].skip ? 'À voir pendant l\'audit' : 'Propre au live, non évaluée'] : lab[s];
      return '<li class="' + l[0] + '"><span class="quiz-tag">' + l[1] + '</span><strong>Fuite ' + num(i) + ' · ' + esc(LEAKS[i].t) + '</strong>' +
        (s ? '<p>' + esc(LEAKS[i].fix) + '</p>' : '') + '</li>';
    }).join('') + '</ol>';
  }

  function showDone(url, who, guides) {
    var q = '?first_name=' + encodeURIComponent(who.first_name) + '&email=' + encodeURIComponent(who.email) + '&phone=' + encodeURIComponent(who.phone);
    // Le guide suit le format du joueur : cash game, tournois (MTT et spins), ou les deux
    if (!guides || !guides.length) guides = [{ kind: 'cash', url: url }];
    var GL = { cash: ['Les 7 fuites en cash game', 'Télécharger le guide cash game'], mtt: ['Les 7 fuites en tournoi', 'Télécharger le guide tournois'] };
    var guide = guides.map(function (g, i) {
      var l = GL[g.kind] || GL.cash;
      return '<div class="quiz-guide"><div><strong>' + (guides.length > 1 ? l[0] : 'Ton guide est prêt') + '</strong><span>' +
        (guides.length > 1 ? 'Le détail et une checklist de session.' : esc(l[0]) + ' en détail et une checklist de session.') + ' Lien valable 24 heures.</span></div>' +
        '<a class="btn btn-ghost"' + (i ? '' : ' id="quiz-dl"') + ' href="' + esc(g.url || '/guide-7-fuites/') + '"' + (g.url ? ' download' : '') + '>' + l[1] + '</a></div>';
    }).join('');
    box.innerHTML = '<p class="eyebrow">Dernière étape</p><h2 class="quiz-q" tabindex="-1">Réserve ton audit offert</h2>' +
      '<p>' + (st.top < 0
        ? 'Aucune fuite nette dans tes réponses. Pendant l\'appel, on vérifie ça sur tes vraies mains et je te dis ce que je changerais en premier.'
        : 'Pendant l\'appel, on part de ta fuite n°1 (' + esc(LEAKS[st.top].t.toLowerCase()) + ') et je te dis ce que je changerais en premier dans ton jeu.') + '</p>' +
      guide +
      '<div class="quiz-book"><iframe src="' + BOOK + q + '" id="r1-vincent_booking" title="Réserver ton audit offert"></iframe></div>' +
      '<p class="muted-s quiz-book-alt">L\'agenda ne s\'affiche pas ? <a href="' + BOOK + q + '" target="_blank" rel="noopener">Ouvre-le dans un nouvel onglet</a>.</p>' +
      '<hr class="sep"><h3>' + (st.top < 0 ? 'Les 7 fuites passées en revue' : 'Tes 7 fuites, par ordre de priorité') + '</h3>' +
      '<p class="muted-s">Travaille-les une par une, dans cet ordre : une fuite surveillée par session.</p>' + ranking();
    if (!document.querySelector('script[src*="form_embed.js"]')) {
      var sc = document.createElement('script'); sc.src = 'https://link.msgsndr.com/js/form_embed.js'; document.body.appendChild(sc);
    }
    box.querySelector('.quiz-q').focus({ preventScroll: true });
    box.scrollIntoView({ block: 'start', behavior: 'smooth' });
  }

  function submit(form) {
    var err = document.getElementById('quiz-error'), btn = document.getElementById('quiz-submit');
    function fail(m) { err.textContent = m; err.hidden = false; }
    err.hidden = true;
    var d = Object.fromEntries(new FormData(form));
    if (!d.first_name.trim()) return fail('Indique ton prénom.');
    if (!/^\S+@\S+\.\S+$/.test(d.email.trim())) return fail('Indique une adresse e-mail valide.');
    if (d.phone.replace(/\D/g, '').length < 8) return fail('Indique un numéro de téléphone valide.');
    if (!form.consent.checked) return fail('Coche la case pour continuer.');
    btn.disabled = true; btn.textContent = 'Envoi…';
    var payload = JSON.stringify({
      first_name: d.first_name.trim(), email: d.email.trim(), phone: d.phone.trim(), website: d.website || '',
      source: 'diagnostic', play: st.profile.play, format: st.profile.format, goal: st.profile.goal,
      leak: st.top + 1, scores: st.scores
    });
    fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: payload })
      .then(function (r) { if (!r.ok) throw new Error('relay'); return r.json(); })
      .then(function (j) {
        ga('generate_lead', { method: 'diagnostic', fuite: st.top < 0 ? 'aucune' : num(st.top) });
        showDone(j.url, { first_name: d.first_name.trim(), email: d.email.trim(), phone: d.phone.trim() }, j.guides);
      })
      .catch(function () {
        btn.disabled = false; btn.textContent = 'Voir mon classement complet';
        fail('Un problème est survenu. Réessaie dans un instant.');
      });
  }

  box.addEventListener('click', function (e) {
    var o = e.target.closest('.quiz-opt');
    if (o) return answer(+o.getAttribute('data-i'));
    var b = e.target.closest('.quiz-back');
    if (!b) return;
    if (b.hasAttribute('data-restart')) { st.step = 0; st.scores = [null, null, null, null, null, null, null]; st.profile = {}; }
    else st.step--;
    showQuestion();
  });
  box.addEventListener('submit', function (e) { e.preventDefault(); submit(e.target); });

  showQuestion();
})();
