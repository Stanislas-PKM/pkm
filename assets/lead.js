// Formulaire lead magnet : envoie les coordonnées à GoHighLevel puis ouvre le guide + la réservation d'appel.
(function () {
  // URL du webhook GoHighLevel qui crée le contact (voir README : « Lead magnet »)
  var ENDPOINT = 'https://harness.vincentcoach.com/pkm-lead-relay/lead';
  var form = document.getElementById('lead-form');
  if (!form) return;
  var err = document.getElementById('form-error');
  var btn = document.getElementById('submit-btn');

  function fail(msg) { err.textContent = msg; err.hidden = false; }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    err.hidden = true;
    var d = Object.fromEntries(new FormData(form));
    if (!d.first_name.trim()) return fail('Indique ton prénom.');
    if (!/^\S+@\S+\.\S+$/.test(d.email)) return fail('Indique une adresse e-mail valide.');
    if (d.phone.replace(/\D/g, '').length < 8) return fail('Indique un numéro de téléphone valide.');
    if (!form.consent.checked) return fail('Coche la case pour continuer.');

    btn.disabled = true; btn.textContent = 'Envoi…';
    var payload = JSON.stringify({
      first_name: d.first_name.trim(), email: d.email.trim(), phone: d.phone.trim(),
      website: d.website || ''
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
        btn.disabled = false; btn.textContent = 'Télécharger le guide gratuit';
        fail('Un problème est survenu. Réessaie dans un instant.');
      });
  });
})();
