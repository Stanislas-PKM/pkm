// Formulaire lead magnet : envoie les coordonnées à GoHighLevel puis ouvre le guide + la réservation d'appel.
(function () {
  // URL du webhook GoHighLevel qui crée le contact (voir README : « Lead magnet »)
  var ENDPOINT = 'https://harness.vincentcoach.com/pkm-lead-relay/lead';
  var form = document.getElementById('lead-form');
  if (!form) return;
  var err = document.getElementById('form-error');
  var btn = document.getElementById('submit-btn');

  var LANG = (document.documentElement.lang || 'fr').slice(0, 2);
  var EN = LANG !== 'fr'; // hors français : pas de téléphone (aucun appel)
  var T = (window.I18N && window.I18N.lead) ? window.I18N.lead : LANG === 'en'
    ? { first: 'Enter your first name.', email: 'Enter a valid email address.', phone: 'Enter a valid phone number.', consent: 'Check the box to continue.', sending: 'Sending…', btn: 'Download the free guide', fail: 'Something went wrong. Try again in a moment.' }
    : { first: 'Indique ton prénom.', email: 'Indique une adresse e-mail valide.', phone: 'Indique un numéro de téléphone valide.', consent: 'Coche la case pour continuer.', sending: 'Envoi…', btn: 'Télécharger le guide offert', fail: 'Un problème est survenu. Réessaie dans un instant.' };

  function fail(msg) { err.textContent = msg; err.hidden = false; }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    err.hidden = true;
    var d = Object.fromEntries(new FormData(form));
    if (!d.first_name.trim()) return fail(T.first);
    if (!/^\S+@\S+\.\S+$/.test(d.email)) return fail(T.email);
    if (!EN && d.phone.replace(/\D/g, '').length < 8) return fail(T.phone); // pas de téléphone sur /en/ (aucun appel)
    if (!form.consent.checked) return fail(T.consent);

    btn.disabled = true; btn.textContent = T.sending;
    var payload = JSON.stringify({
      first_name: d.first_name.trim(), email: d.email.trim(), phone: (d.phone || '').trim(),
      website: d.website || '', lang: LANG
    });
    fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: payload })
      .then(function (r) {
        if (!r.ok) throw new Error('relay');
        return r.json();
      })
      .then(function (j) {
        if (j.url) document.getElementById('dl-btn').href = j.url;
        if (window.gtag) gtag('event', 'generate_lead', { method: 'guide-7-fuites' });
        document.getElementById('step-form').hidden = true;
        document.getElementById('step-done').hidden = false;
        if (j.url) document.getElementById('dl-btn').click();
      })
      .catch(function () {
        btn.disabled = false; btn.textContent = T.btn;
        fail(T.fail);
      });
  });
})();
