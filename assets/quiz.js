// Diagnostic « Quelle fuite te coûte le plus cher ? » : 3 questions de profil + 1 situation par fuite.
// Le résultat s'affiche sans contact ; le formulaire débloque le classement, le guide et la réservation de l'audit (agenda intégré).
(function () {
  var ENDPOINT = 'https://harness.vincentcoach.com/pkm-lead-relay/lead';
  var BOOK = 'https://api.leadconnectorhq.com/widget/bookings/r1-vincent';
  var box = document.getElementById('quiz');
  if (!box) return;

  var LANG = (document.documentElement.lang || 'fr').slice(0, 2);
  var EN = LANG !== 'fr'; // hors français (/en/, /es/, /pt/...) : pas de téléphone, pas d'appel (décision du 19/12)
  var X = (window.I18N && window.I18N.quiz) || null; // textes des autres langues : assets/i18n/<code>.js

  var PROFILE_FR = [
    { key: 'play', q: 'Tu joues surtout…', a: [['live', 'En live'], ['online', 'Online'], ['mixte', 'Les deux']] },
    { key: 'format', q: 'Ton format…', a: [['cash', 'Cash game'], ['tournois', 'Tournois (MTT)'], ['spin', 'Spins'], ['mixte', 'Plusieurs formats']] },
    { key: 'goal', q: 'Ton objectif au poker…', a: [['plaisir', 'Me faire plaisir sans perdre'], ['complement', 'Un complément de revenu régulier'], ['vivre', 'En vivre']] }
  ];
  // Une situation par fuite ; réponses dans l'ordre 2 points (fuite nette), 1, 0 (solide)
  var LEAKS_FR = [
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
  var PROFILE_EN = [
    { key: 'play', q: 'You mostly play…', a: [['live', 'Live'], ['online', 'Online'], ['mixte', 'Both']] },
    { key: 'format', q: 'Your main format…', a: [['cash', 'Cash games'], ['tournois', 'Tournaments (MTT)'], ['spin', 'Spins'], ['mixte', 'Several formats']] },
    { key: 'goal', q: 'Your goal in poker…', a: [['plaisir', 'Have fun without losing money'], ['complement', 'A steady side income'], ['vivre', 'Make a living from it']] }
  ];
  var LEAKS_EN = [
    { t: 'Playing live preflop like it\'s online', live: true,
      q: 'Three players limp in front of you and you have a good hand. You raise…',
      a: ['To my usual size', 'A bit bigger, by feel', 'Bigger for each limper, to play the flop heads-up'],
      why: 'Live, players limp and call to see flops. With a fixed raise size, four players call and you end up in a multiway pot you can\'t control.',
      fix: 'Count the limpers before you raise and adjust your size: the goal is to play the flop heads-up, with the initiative.' },
    { t: 'Playing without taking notes', live: true,
      q: 'During the hands you\'re not in, you…',
      a: ['Look at my phone', 'Follow the hand without writing anything down', 'Watch and take notes on every player'],
      why: 'Live, you have no HUD and no stats. All you know about your opponents is what you see at the table.',
      fix: 'Number the seats and write one line per player: what they play, their bet sizes, the hands they show down.' },
    { t: 'Playing everyone the same way', skip: true,
      q: 'The player on your left: what type of player are they?',
      a: ['No idea', 'A vague idea', 'I know, and I adapt my game'],
      why: 'The same hand gets played three different ways depending on who you\'re up against. If you don\'t read your opponents, you leave most of the money on the table.',
      fix: 'Figure out each player\'s type in the first 30 minutes. At a 1/2 table, about 60% of players are passive and straightforward.' },
    { t: 'Going with your gut',
      q: 'When you bet, do you know why?',
      a: ['Often on gut feel', 'It depends on the hand', 'I always ask myself the same questions, in the same order'],
      why: 'Without a plan, every spot becomes improvisation. And under pressure, improvisation turns into mistakes.',
      fix: 'On every flop where you\'re not in the hand, ask yourself one question: who does this flop help? The preflop raiser, or the caller?' },
    { t: 'Calling the river "just to see"',
      q: 'A passive player bets big on the river and you have a medium-strength hand.',
      a: ['I call, he could be bluffing', 'I hesitate, and usually call', 'I fold'],
      why: 'Against most players, calling "because he could be bluffing" is one of the most reliable ways to lose money in a session.',
      fix: 'A passive player who wakes up on the river almost always has it: fold your medium hands. Keep your calls for aggressive players.' },
    { t: 'Staying at the table to get even',
      q: 'You just lost a big pot.',
      a: ['I stay to win it back', 'I keep playing, but I can tell I\'m playing worse', 'I have a set stop-loss: I take a break or I leave'],
      why: 'Most players don\'t lose their money with a cool head. They lose it in the two hours after a big pot goes the wrong way.',
      fix: 'Set your stop-loss and your end time before you sit down. At the first sign of tilt, get up for 10 minutes.' },
    { t: 'A bankroll with no rules',
      q: 'Your bankroll…',
      a: ['I don\'t know how many buy-ins I have', 'I have a rough idea, but no rules', 'I have written rules for moving up and down'],
      why: 'You can have enough money to play and still not enough to last. Without rules, one downswing is all it takes to knock you out of the game.',
      fix: 'Count your buy-ins: 30 for your stakes if you have a job, 50 if you play for a living. And write down your rules for moving up and down while you\'re calm.' }
  ];
  var PROFILE = X ? X.PROFILE : EN ? PROFILE_EN : PROFILE_FR, LEAKS = X ? X.LEAKS : EN ? LEAKS_EN : LEAKS_FR;
  var T = X ? X.T : EN ? {
    qof: 'Question {n} of {t}', back: '← Previous question', res: 'Your result', none: 'Solid base: no obvious leak',
    noneP: 'You answered like a player who already has a framework. Your next step is about precision: reading player types, and using the same thought process on every decision.',
    todo: 'Your fix for next session', top: 'Your #1 leak', gateH: 'Get your full ranking of the 7 leaks',
    gateP: 'Your 7 leaks ranked by priority and the free 12-page PDF guide.',
    first: 'First name', email: 'Email', phone: 'Phone', phoneOpt: '(optional)',
    consent: 'I agree that Vincent Coach Poker may contact me by email about poker. I can unsubscribe at any time (<a href="/mentions-legales/" hreflang="fr">legal notice</a>).',
    submit: 'See my full ranking', restart: 'Restart the diagnostic',
    hi: 'Priority', mid: 'Keep an eye on it', ok: 'Solid', skipped: 'Not covered by this quiz', liveOnly: 'Live only, not assessed', leak: 'Leak',
    g: { cash: ['The 7 leaks in cash games', 'Download the cash game guide'], mtt: ['The 7 leaks in tournaments', 'Download the tournament guide'] },
    ready: 'Your PDF guide', detailN: 'Every leak in detail, with a session checklist.', detail1: ', in detail, with a session checklist.', valid: ' Link valid for 24 hours.',
    last: 'Your results', book: 'Your guide is ready',
    bookNone: 'No clear leak in your answers. The guide and its session checklist will help you keep it that way.',
    bookTop: 'Start with your #1 leak ({l}): the guide covers it in detail, with a checklist for your next session.',
    bookTitle: 'Your guide', agenda: 'Page not showing? <a href="{u}" target="_blank" rel="noopener">Open it in a new tab</a>.',
    rankNone: 'The 7 leaks reviewed', rankTop: 'Your 7 leaks, in order of priority', rankP: 'Work on them one at a time, in this order: one leak per session.',
    eFirst: 'Enter your first name.', eEmail: 'Enter a valid email address.', ePhone: 'Enter a valid phone number.', eConsent: 'Check the box to continue.',
    sending: 'Sending…', eFail: 'Something went wrong. Try again in a moment.'
  } : {
    qof: 'Question {n} sur {t}', back: '← Question précédente', res: 'Ton résultat', none: 'Bonne base : aucune fuite évidente',
    noneP: 'Tes réponses sont celles d\'un joueur qui a déjà un cadre. Ton prochain cap se joue sur la précision : la lecture des profils et une méthode de raisonnement, toujours la même, à chaque décision.',
    todo: 'À faire dès ta prochaine session', top: 'Ta fuite n°1', gateH: 'Reçois ton classement complet des 7 fuites',
    gateP: 'Tes 7 fuites classées par priorité, le guide PDF de 12 pages, et un créneau pour ton audit offert avec Vincent.',
    first: 'Prénom', email: 'E-mail', phone: 'Téléphone', phoneOpt: '(pour te joindre si tu réserves ton appel)',
    consent: 'J\'accepte que Vincent Coach Poker me contacte par e-mail et par téléphone au sujet du poker. Je peux me désinscrire à tout moment (<a href="/mentions-legales/">mentions légales</a>).',
    submit: 'Voir mon classement complet', restart: 'Refaire le diagnostic',
    hi: 'Prioritaire', mid: 'À surveiller', ok: 'Solide', skipped: 'À voir pendant l\'audit', liveOnly: 'Propre au live, non évaluée', leak: 'Fuite',
    g: { cash: ['Les 7 fuites en cash game', 'Télécharger le guide cash game'], mtt: ['Les 7 fuites en tournoi', 'Télécharger le guide tournois'] },
    ready: 'Ton guide est prêt', detailN: 'Le détail et une checklist de session.', detail1: ' en détail et une checklist de session.', valid: ' Lien valable 24 heures.',
    last: 'Dernière étape', book: 'Réserve ton audit offert',
    bookNone: 'Aucune fuite nette dans tes réponses. Pendant l\'appel, on vérifie ça sur tes vraies mains et je te dis ce que je changerais en premier.',
    bookTop: 'Pendant l\'appel, on part de ta fuite n°1 ({l}) et je te dis ce que je changerais en premier dans ton jeu.',
    bookTitle: 'Réserver ton audit offert', agenda: 'L\'agenda ne s\'affiche pas ? <a href="{u}" target="_blank" rel="noopener">Ouvre-le dans un nouvel onglet</a>.',
    rankNone: 'Les 7 fuites passées en revue', rankTop: 'Tes 7 fuites, par ordre de priorité', rankP: 'Travaille-les une par une, dans cet ordre : une fuite surveillée par session.',
    eFirst: 'Indique ton prénom.', eEmail: 'Indique une adresse e-mail valide.', ePhone: 'Indique un numéro de téléphone valide.', eConsent: 'Coche la case pour continuer.',
    sending: 'Envoi…', eFail: 'Un problème est survenu. Réessaie dans un instant.'
  };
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
      '<p class="quiz-count">' + T.qof.replace('{n}', st.step + 1).replace('{t}', all.length) + '</p>' +
      '<h2 class="quiz-q" tabindex="-1">' + esc(q.q) + '</h2>' +
      '<div class="quiz-opts">' + opts.map(function (o, i) { return '<button type="button" class="quiz-opt" data-i="' + (ord ? ord[i] : i) + '">' + esc(o) + '</button>'; }).join('') + '</div>' +
      (st.step > 0 ? '<button type="button" class="quiz-back">' + T.back + '</button>' : '');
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
      ? '<p class="eyebrow">' + T.res + '</p><h2 class="quiz-q" tabindex="-1">' + T.none + '</h2>' +
        '<p>' + T.noneP + '</p>' +
        '<div class="quiz-fix"><strong>' + T.todo + '</strong><p>' + esc(LEAKS[3].fix) + '</p></div>'
      : '<p class="eyebrow">' + T.top + '</p><h2 class="quiz-q" tabindex="-1">' + esc(LEAKS[top].t) + '</h2>' +
        '<p>' + esc(LEAKS[top].why) + '</p>' +
        '<div class="quiz-fix"><strong>' + T.todo + '</strong><p>' + esc(LEAKS[top].fix) + '</p></div>';
    box.innerHTML = head +
      '<hr class="sep">' +
      '<div id="quiz-gate">' +
      '<h3>' + T.gateH + '</h3>' +
      '<p class="muted-s">' + T.gateP + '</p>' +
      '<form id="quiz-form" novalidate>' +
      '<label>' + T.first + '<input type="text" name="first_name" autocomplete="given-name" required></label>' +
      '<label>' + T.email + '<input type="email" name="email" autocomplete="email" required></label>' +
      (EN ? '' : '<label>' + T.phone + ' <span class="opt">' + T.phoneOpt + '</span><input type="tel" name="phone" autocomplete="tel" required></label>') + // pas de téléphone sur /en/ (aucun appel)
      '<label class="check"><input type="checkbox" name="consent" required><span>' + T.consent + '</span></label>' +
      '<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">' +
      '<p class="form-error" id="quiz-error" role="alert" hidden></p>' +
      '<button class="btn" type="submit" id="quiz-submit">' + T.submit + '</button>' +
      '</form>' +
      '<button type="button" class="quiz-back" data-restart>' + T.restart + '</button>' +
      '</div>';
    box.querySelector('.quiz-q').focus({ preventScroll: true });
    box.scrollIntoView({ block: 'start', behavior: 'smooth' });
  }

  function ranking() {
    var order = PRIORITY.slice().sort(function (a, b) {
      var sa = st.scores[a] == null ? -1 : st.scores[a], sb = st.scores[b] == null ? -1 : st.scores[b];
      return sb - sa || PRIORITY.indexOf(a) - PRIORITY.indexOf(b);
    });
    var lab = { 2: ['hi', T.hi], 1: ['mid', T.mid], 0: ['ok', T.ok] };
    return '<ol class="quiz-rank">' + order.map(function (i) {
      var s = st.scores[i], l = s == null ? ['na', LEAKS[i].skip ? T.skipped : T.liveOnly] : lab[s];
      return '<li class="' + l[0] + '"><span class="quiz-tag">' + l[1] + '</span><strong>' + T.leak + ' ' + num(i) + ' · ' + esc(LEAKS[i].t) + '</strong>' +
        (s ? '<p>' + esc(LEAKS[i].fix) + '</p>' : '') + '</li>';
    }).join('') + '</ol>';
  }

  function showDone(url, who, guides) {
    var q = '?first_name=' + encodeURIComponent(who.first_name) + '&email=' + encodeURIComponent(who.email) + '&phone=' + encodeURIComponent(who.phone);
    // Le guide suit le format du joueur : cash game, tournois (MTT et spins), ou les deux
    if (!guides || !guides.length) guides = [{ kind: 'cash', url: url }];
    var GL = T.g;
    var guide = guides.map(function (g, i) {
      var l = GL[g.kind] || GL.cash;
      return '<div class="quiz-guide"><div><strong>' + (guides.length > 1 ? l[0] : T.ready) + '</strong><span>' +
        (guides.length > 1 ? T.detailN : esc(l[0]) + T.detail1) + T.valid + '</span></div>' +
        '<a class="btn btn-ghost"' + (i ? '' : ' id="quiz-dl"') + ' href="' + esc(g.url || '/guide-7-fuites/') + '"' + (g.url ? ' download' : '') + '>' + l[1] + '</a></div>';
    }).join('');
    box.innerHTML = '<p class="eyebrow">' + T.last + '</p><h2 class="quiz-q" tabindex="-1">' + T.book + '</h2>' +
      '<p>' + (st.top < 0
        ? T.bookNone
        : T.bookTop.replace('{l}', esc(LANG === 'de' ? LEAKS[st.top].t : LEAKS[st.top].t.charAt(0).toLowerCase() + LEAKS[st.top].t.slice(1)))) /* allemand : majuscules des noms */ + '</p>' +
      guide +
      (EN ? '' : '<div class="quiz-book"><iframe src="' + BOOK + q + '" id="r1-vincent_booking" title="' + T.bookTitle + '"></iframe></div>' +
      '<p class="muted-s quiz-book-alt">' + T.agenda.replace('{u}', BOOK + q) + '</p>') + // sur /en/ : résultats et guide, sans rendez-vous
      '<hr class="sep"><h3>' + (st.top < 0 ? T.rankNone : T.rankTop) + '</h3>' +
      '<p class="muted-s">' + T.rankP + '</p>' + ranking();
    if (!EN && !document.querySelector('script[src*="form_embed.js"]')) {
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
    if (!d.first_name.trim()) return fail(T.eFirst);
    if (!/^\S+@\S+\.\S+$/.test(d.email.trim())) return fail(T.eEmail);
    if (!EN && d.phone.replace(/\D/g, '').length < 8) return fail(T.ePhone);
    if (!form.consent.checked) return fail(T.eConsent);
    btn.disabled = true; btn.textContent = T.sending;
    var payload = JSON.stringify({
      first_name: d.first_name.trim(), email: d.email.trim(), phone: (d.phone || '').trim(), website: d.website || '',
      source: 'diagnostic', play: st.profile.play, format: st.profile.format, goal: st.profile.goal,
      leak: st.top + 1, scores: st.scores, lang: LANG
    });
    fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: payload })
      .then(function (r) { if (!r.ok) throw new Error('relay'); return r.json(); })
      .then(function (j) {
        ga('generate_lead', { method: 'diagnostic', fuite: st.top < 0 ? 'aucune' : num(st.top) });
        showDone(j.url, { first_name: d.first_name.trim(), email: d.email.trim(), phone: (d.phone || '').trim() }, j.guides);
      })
      .catch(function () {
        btn.disabled = false; btn.textContent = T.submit;
        fail(T.eFail);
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
