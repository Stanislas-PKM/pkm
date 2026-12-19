#!/usr/bin/env python3
"""Genere en/index.html (accueil en anglais) a partir de index.html.

La structure HTML reste celle de l'accueil francais : seul le texte change,
via la table TEXT ci-dessous (francais exact -> anglais). Chaque entree doit
se trouver dans index.html le nombre de fois indique (1 par defaut) : si une
phrase de l'accueil francais change, le script s'arrete en la nommant, ce
qui signale que la traduction est a revoir.

Usage : python3 tools/en_home.py           ecrit en/index.html
        python3 tools/en_home.py --check   verifie sans ecrire (code 1 si
                                           en/index.html n'est pas a jour)
"""

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "en" / "index.html"
SITE = "https://vincentcoachpoker.com"

TITLE = "Vincent Coach Poker · Poker Coach for Players Who Want to Win"
DESC = "Poker coach Vincent helps poker players become winners and build a steady income at the tables. Take the free 9-question leak diagnostic."
OG_DESC = "Find out how to make up to €5,000 a month playing poker, without being at the mercy of variance."

# Pages qui n'ont pas encore de version anglaise : le lien reste vers la page
# francaise, annonce comme telle (hreflang="fr"). A retirer page par page
# quand /en/<page>/ existe (voir EN_PAGES).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from en_pages import EN_PATHS as EN_PAGES  # noqa: E402

# (francais, anglais[, nombre d'occurrences attendu])
TEXT = [
    ('>La Salle du Temps</a>', '>The Hyperbolic Time Chamber</a>', 2),
    # Navigation et pied de page
    ('<li><a href="/en/" aria-current="page">Accueil</a></li>',
     '<li><a href="/en/" aria-current="page">Home</a></li>'),
    ('<li><a href="/en/">Accueil</a></li>', '<li><a href="/en/">Home</a></li>'),
    ('>Mon parcours</a>', '>My story</a>', 2),
    ('>Témoignages</a>', '>Testimonials</a>', 2),
    ('>Articles</a>', '>Blog</a>', 2),
    ('>Diagnostic offert</a>', '>Free diagnostic</a>'),
    ('<li><a href="/en/" hreflang="en" lang="en">English</a></li>',
     '<li><a href="/" hreflang="fr" lang="fr">Français</a></li>'),
    ('aria-label="Ouvrir le menu"', 'aria-label="Open the menu"'),
    ("Ma mission, aider les joueurs de poker à générer un revenu régulier et durable aux tables grâce à la méthode de L'Équation 3D.",
     "My mission: helping poker players build a steady, lasting income at the tables with the 3D Equation method."),
    ('<h3>Réseaux</h3>', '<h3>Social</h3>'),
    ('<h3>Liens</h3>', '<h3>Links</h3>'),
    ('>Guide des 7 fuites</a>', '>The 7 leaks guide</a>'),
    ('>CGV</a>', '>Terms of sale</a>'),
    ('>Mentions légales</a>', '>Legal notice</a>'),

    # Hero
    ('alt="Vincent à une table de poker en tournoi"',
     'alt="Vincent at a poker table during a tournament"'),
    ("<h1>Coach poker&nbsp;: on aide les joueurs de poker à devenir rentables et à générer un revenu régulier aux tables</h1>",
     "<h1>Poker coach: we help poker players become winners and earn a steady income at the tables</h1>"),
    ("Découvrez comment générer jusqu'à 5000&nbsp;€ par mois grâce au poker, sans subir la variance.",
     "Find out how to make up to €5,000 a month playing poker, without being at the mercy of variance."),
    ('>Faire le diagnostic offert</a>', '>Take the free diagnostic</a>', 4),
    ('>ou découvre la chaîne YouTube</a>', '>or visit the YouTube channel</a>'),

    # Preuves
    ('<span>élèves accompagnés en 2 ans</span>', '<span>players coached in 2 years</span>'),
    ('+20&nbsp;000&nbsp;€</strong><span>en 30 jours pour Adrien, élève</span>',
     '+€20,000</strong><span>in 30 days for my student Adrien</span>'),
    ('100&nbsp;000&nbsp;€+</strong><span>de profits aux tables en 2025, autant en 2026</span>',
     '€100,000+</strong><span>in profit at the tables in 2025, and the same again in 2026</span>'),
    ('+11&nbsp;000&nbsp;€</strong><span>en 3 mois pour Mohamed, élève</span>',
     '+€11,000</strong><span>in 3 months for my student Mohamed</span>'),
    ('7 à 10&nbsp;000&nbsp;€</strong><span>par mois pour Guillaume, à Marrakech</span>',
     '€7,000 to €10,000</strong><span>a month for Guillaume, in Marrakech</span>'),

    # Diagnostic
    ('<span class="da-lab">Diagnostic offert</span>', '<span class="da-lab">Free diagnostic</span>'),
    ('Trouve la fuite qui te coûte le plus cher.', "Find the leak that's costing you the most."),
    ("Neuf questions sur ta façon de jouer, en live comme en ligne. Ta fuite n°1 s'affiche tout de suite, sans e-mail.",
     "Nine questions about how you play, live and online. Your #1 leak shows up right away, no email needed."),
    ('<strong>Tu réponds à 9 questions</strong> sur tes sessions.',
     '<strong>You answer 9 questions</strong> about your sessions.'),
    ('<strong>Tu vois ta fuite n°1</strong> et ce que tu peux corriger dès ta prochaine session.',
     '<strong>You see your #1 leak</strong> and what you can fix in your very next session.'),
    ('<strong>Tu reçois ton classement des 7 fuites</strong> et le guide PDF offert.',
     '<strong>You get your ranking of the 7 leaks</strong> and the free PDF guide.'),
    ('<strong>Tu réserves ton audit offert</strong> avec Vincent pour en parler.',
     '<strong>You work on one leak per session</strong> with the guide\'s checklist.'),
    ('alt="Aperçu flouté du guide PDF Les 7 fuites qui vident ta bankroll"',
     'alt="Blurred preview of the PDF guide The 7 leaks draining your bankroll"'),
    ('Offert à la fin du diagnostic', 'Yours free at the end of the diagnostic'),
    ('<h2>Les 7 fuites qui vident ta bankroll</h2>', '<h2>The 7 leaks draining your bankroll</h2>'),
    ('Le guide PDF offert de 12 pages pour repérer les erreurs qui te coûtent le plus en cash game live.',
     'A free 12-page PDF guide to spot the mistakes that cost you the most in live cash games.'),
    ('<div class="da-q" id="da-q">',
     '<div class="da-q" id="da-q"'
     ' data-leak-t="Leak spotted: staying at the table to get even"'
     ' data-leak-p="Most players don\'t lose their money with a cool head. They lose it in the two hours after a big pot goes the wrong way."'
     ' data-ok-t="Good instinct"'
     ' data-ok-p="Setting a stop-loss before you sit down is what protects your session after you lose a big pot."'
     ' data-cta="Answer all 9 questions and see your #1 leak">'),
    ('<span>Une des 9 questions du diagnostic</span><span>Essaie</span>',
     '<span>One of the 9 diagnostic questions</span><span>Try it</span>'),
    ('Tu viens de perdre un gros coup.', "You've just lost a big pot."),
    ('>Je reste pour me refaire</button>', '>I stay to win it back</button>'),
    ("J'ai une perte maximale fixée : je fais une pause ou je pars",
     "I have a set stop-loss: I take a break or I leave"),
    ('Je continue, mais je sens que je joue moins bien',
     "I keep playing, but I can tell I'm playing worse"),

    # Videos
    ('Ils ont rejoint La Salle du Temps pour devenir rentables au poker',
     'They joined the Hyperbolic Time Chamber to become winning poker players'),
    ('title="Adrien : endetté à +20 000 € en 30 jours grâce au poker"',
     'title="Adrien: from in debt to +€20,000 in 30 days with poker (video in French)"'),
    ("title=\"Mohamed : +11 000 € en 3 mois, d'employé à semi-pro de poker\"",
     'title="Mohamed: +€11,000 in 3 months, from employee to semi-pro (video in French)"'),
    ('title="Elle quitte tout à 24 ans pour devenir pro de poker à Budapest"',
     'title="She left everything at 24 to play poker for a living in Budapest (video in French)"'),
    ('<strong>+20&nbsp;000&nbsp;€ en 30 jours</strong><span>Adrien, endetté après la liquidation de son entreprise</span>',
     '<strong>+€20,000 in 30 days</strong><span>Adrien, in debt after his business was liquidated</span>'),
    ("<strong>+11&nbsp;000&nbsp;€ en 3 mois</strong><span>Mohamed, d'employé à semi-pro de poker</span>",
     '<strong>+€11,000 in 3 months</strong><span>Mohamed, from employee to semi-pro poker player</span>'),
    ('<strong>Pro de poker à 24 ans</strong><span>Elle quitte tout à 24 ans pour devenir pro à Budapest</span>',
     '<strong>Poker pro at 24</strong><span>She left everything at 24 to go pro in Budapest</span>'),

    # Accompagnement
    ('Devenir libre financièrement avec le poker', 'Financial freedom through poker'),
    ('<h2>La solution n°1 pour les joueurs de poker</h2>',
     '<h2>The #1 solution for poker players</h2>'),
    ("Avec La Salle du Temps, tu vas accéder à toutes les clés pour générer jusqu'à 5000&nbsp;€ tous les mois grâce au poker, sans dépendre de la chance et sans jouer des limites énormes.",
     "With the Hyperbolic Time Chamber, you get everything you need to make up to €5,000 a month from poker, without relying on luck or playing huge stakes."),
    ('Une communauté de joueurs motivés', 'A community of driven players'),
    ('Un suivi personnel dédié à ta réussite', 'One-on-one guidance focused on your success'),
    ('Accès à vie', 'Lifetime access'),
    ('>Découvrir La Salle du Temps</a>', '>Discover the Hyperbolic Time Chamber</a>'),
    ('La solution n°1 pour les joueurs <br>de poker', 'The #1 solution <br>for poker players'),
    ('Une méthode de prise de décision basée sur les probabilités',
     'A decision-making method built on probabilities'),
    ('Une préparation mentale pour performer aux tables',
     'Mental preparation to perform at the tables'),
    ('<p>Un suivi personnalisé</p>', '<p>One-on-one coaching</p>'),

    # Temoignages
    ('<h2>Témoignages vidéo</h2>', '<h2>Video testimonials</h2>'),
    ('Nos joueurs partagent leur expérience', 'Our players share their experience (videos in French)'),
    ('aria-label="Témoignage précédent"', 'aria-label="Previous testimonial"'),
    ('aria-label="Témoignage suivant"', 'aria-label="Next testimonial"'),
    ('aria-label="Témoignages vidéo de joueurs"', 'aria-label="Video testimonials from players"'),
    ('title="Témoignage 2"', 'title="Testimonial 2"'),
    ('title="Témoignage 4"', 'title="Testimonial 4"'),
    ('title="Témoignage 5"', 'title="Testimonial 5"'),

    # Qui suis-je
    ('alt="Vincent Bellepaume, coach poker, à une table de cash game"', 'alt="Vincent Bellepaume, poker coach, at a cash game table"'),
    ('<span class="da-lab">Le patron</span>', '<span class="da-lab">Your coach</span>'),
    ('<h2>Qui suis-je&nbsp;?</h2>', '<h2>Who am I?</h2>'),
    ('« Chaque gros pot, je le joue avec les mêmes 4&nbsp;questions. »',
     '“I play every big pot with the same 4 questions.”'),
    ("Moi c'est Vincent, je vis pleinement du poker depuis plusieurs années. J'ai commencé à grinder en 2019. Entre-temps, je suis passé par les tables de Montréal, Vegas et Malte, et je vis aujourd'hui à Budapest. L'année dernière, j'ai généré plus de 100&nbsp;000&nbsp;€ de profit aux tables.",
     "I'm Vincent, and poker has been my full-time living for several years. I started grinding in 2019. Since then I've played in Montreal, Vegas and Malta, and I now live in Budapest. Last year I made over €100,000 in profit at the tables."),
    ("Aujourd'hui, j'accompagne les joueurs à passer de perdant ou break-even à libre financièrement grâce au poker, en les aidant à générer entre 1500 et 5000&nbsp;€ tous les mois (suivant le temps passé aux tables).",
     "Today I help players go from losing or break-even to financially free through poker, making €1,500 to €5,000 a month (depending on how much time they spend at the tables)."),
    ('>Découvrir mon parcours</a>', '>Read my story</a>'),
    ('<span>Montréal</span>', '<span>Montreal</span>'),
    ('<span>Malte</span>', '<span>Malta</span>'),

    # FAQ
    ('<span class="badge">F.A.Q</span>', '<span class="badge">FAQ</span>'),
    ('<h2>Questions fréquentes sur La Salle du Temps</h2>',
     '<h2>Frequently asked questions about the Hyperbolic Time Chamber</h2>'),
    ("Clarifie tes doutes pour te lancer en confiance dans l'aventure La Salle du Temps",
     "Get answers to your questions so you can join the Hyperbolic Time Chamber with confidence"),
    ("Qu'est-ce que La Salle du Temps&nbsp;?", "What is the Hyperbolic Time Chamber?"),
    ("La Salle du Temps est un mentorat destiné aux joueurs de poker qui veulent développer un revenu régulier aux tables. Je les aide à générer un revenu stable en CashGame, tournoi ou autres formats.",
     "The Hyperbolic Time Chamber is a mentoring program for poker players who want to build a steady income at the tables. I help them earn consistently in cash games, tournaments and other formats."),
    ("Ce programme est-il adapté à tout le monde&nbsp;?", "Is this program right for everyone?"),
    ("Non. Il est destiné aux joueurs réellement motivés à devenir rentables, qu'ils stagnent, soient break-even ou perdants aujourd'hui. Les débutants déterminés sont les bienvenus.",
     "No. It's for players who are serious about becoming winning players, whether they're stuck, breaking even or losing right now. Determined beginners are welcome."),
    ("J'ai déjà suivi d'autres formations de poker. Est-ce que ça peut m'aider quand même&nbsp;?",
     "I've already taken other poker courses. Can this still help me?"),
    ("La plupart des joueurs que j'accompagne avaient déjà étudié le poker avant. Ce n'est pas un problème. La Salle du Temps est faite pour toi si tu veux enfin une méthode de décision claire et un accompagnement humain pour passer à la rentabilité.",
     "Most of the players I work with had already studied poker. That's not a problem. The Hyperbolic Time Chamber is for you if you finally want a clear decision-making method and a real coach in your corner to help you start winning."),
    ("Quelle est la différence avec les autres formations de poker&nbsp;?",
     "How is it different from other poker courses?"),
    ("La plupart des formations t'enseignent des concepts isolés&nbsp;: des ranges, de la GTO, du postflop. Le souci, c'est que tout reste cloisonné et qu'au moment de décider, tu joues au feeling. La Salle du Temps te donne un système complet où chaque élément se connecte, et je t'accompagne personnellement pour l'appliquer à ton jeu.",
     "Most courses teach you isolated concepts: ranges, GTO, postflop play. The problem is that it all stays in separate boxes, so when it's time to make a decision, you go with your gut. The Hyperbolic Time Chamber gives you a complete system where every piece connects, and I work with you personally to apply it to your game."),
    ("Combien de temps faut-il y consacrer&nbsp;?", "How much time do I need to put in?"),
    ("En moyenne 1&nbsp;heure par jour, soit 7 à 10&nbsp;heures par semaine. Même avec un travail ou une vie de famille, c'est suffisant pour mettre la méthode en place et progresser.",
     "About an hour a day on average, so 7 to 10 hours a week. Even with a job or a family, that's enough to put the method into practice and improve."),
    ("Est-ce que ça marche en tournoi ou seulement en CashGame&nbsp;?",
     "Does it work for tournaments, or only for cash games?"),
    ("La méthode fonctionne dans tous les formats. Dans le mentorat nous travaillons ton format de jeu, l'idée est que le programme est adapté à tes besoins &amp; problématiques.",
     "The method works in every format. In the mentoring program, we work on the format you play, so everything is tailored to your needs and the problems you're running into."),
    ("Le poker, ce n'est pas juste de la chance&nbsp;?", "Isn't poker just luck?"),
    ("À court terme, la variance joue. Mais sur la durée, ce sont tes décisions qui font ta rentabilité. Toute la méthode sert justement à prendre de meilleures décisions, encore et encore, pour que le résultat suive.",
     "In the short run, variance plays its part. But over the long run, your decisions are what make you a winning player. The whole method is about making better decisions, again and again, so the results follow."),
    ("Combien de temps pour voir des résultats&nbsp;?", "How long before I see results?"),
    ("Ça dépend de ton niveau d'engagement et de ta rapidité à appliquer la méthode. Certains joueurs voient des changements dès les premières semaines, d'autres mettent un peu plus de temps. Je respecte le rythme de chacun et je t'accompagne à chaque étape.",
     "It depends on how committed you are and how fast you apply the method. Some players see changes in the first few weeks, others take a little longer. I respect everyone's pace and I'm with you every step of the way."),
    ("Pourquoi les places sont-elles limitées&nbsp;?", "Why are spots limited?"),
    ("Parce que c'est une vraie solution complète, pas une formation où tu es seul face à des vidéos. Comme chaque joueur me demande du temps, je préfère travailler avec un petit groupe motivé plutôt qu'avec une foule.",
     "Because it's a complete program, not a course where you're left alone with a bunch of videos. Every player gets real time from me, so I'd rather work with a small, motivated group than with a crowd."),
    ("Est-ce que je ne peux pas y arriver seul, avec les infos gratuites en ligne&nbsp;?",
     "Can't I get there on my own with all the free content online?"),
    ("Oui, tu peux essayer seul. Mais l'objectif du mentorat, c'est d'accélérer ta progression, de t'éviter de perdre des mois à tester des choses qui ne marchent pas, et de ne pas griller ta bankroll en chemin.",
     "Yes, you can try on your own. But the point of mentoring is to speed up your progress, save you months of testing things that don't work, and keep you from burning through your bankroll along the way."),

    # Ajouts de l'accueil depuis le 17/12 (version claire, SEO)
    ('alt="Tracker de Vincent : 108,7 k€ de profit net"', 'alt="Vincent\'s tracker: €108.7k net profit"'),
    ('alt="Résultats de Théo depuis le début du coaching"', 'alt="Théo\'s results since starting coaching"'),
    ('alt="Résultats de Didier Eugène"', 'alt="Didier Eugène\'s results"', 2),
    ('alt="Message d\'un élève de Vincent"', 'alt="Message from one of Vincent\'s students"', 5),
    ('alt="Résultats de Mohamed"', 'alt="Mohamed\'s results"'),
    ('alt="Résultats de Hugo"', 'alt="Hugo\'s results"'),
    ('alt="Résultat de Mohamed en live 750 €"', 'alt="Mohamed\'s €750 live result"'),
    ('alt="Résultats de Théo"', 'alt="Théo\'s results"'),
    ('>Voir tous les témoignages</a>', '>See all testimonials</a>'),
    ('alt="Vincent à une table du Playground Poker, à Montréal"', 'alt="Vincent at a table at Playground Poker, in Montreal"'),
    ('>Coaching poker</a>', '>Poker coaching</a>'),

    # YouTube
    ('<h2>Progresse gratuitement sur YouTube</h2>', '<h2>Get better for free on YouTube</h2>'),
    ('Stratégie, mindset, bankroll&nbsp;: retrouve toutes mes vidéos pour progresser vers la rentabilité.',
     'Strategy, mindset, bankroll: all my videos to help you become a winning player (in French).'),
    ('>Découvrir la chaîne YouTube</a>', '>Visit the YouTube channel</a>'),
]


def absolutize(page):
    """L'accueil francais utilise des chemins relatifs : sous /en/ il faut
    des chemins absolus."""
    page = re.sub(r'(href|src)="\./"', r'\1="/"', page)
    page = re.sub(r'(href|src|srcset)="(?!https?:|/|#|mailto:|tel:)', r'\1="/', page)
    # srcset : chaque source apres une virgule
    page = re.sub(r', (assets/)', r', /\1', page)
    return page


def localize_links(page):
    def repl(m):
        path = m.group(2)
        if path in EN_PAGES:
            return f'{m.group(1)}href="{EN_PAGES[path]}"'
        if path.startswith("/assets/") or path.startswith("/favicon") or path.startswith("/en/"):
            return m.group(0)
        return f'{m.group(1)}href="{path}" hreflang="fr"'
    return re.sub(r'(<a (?:[^>]*? )?)href="(/[^"#]*)"', repl, page)


def faq_jsonld(page):
    items = []
    for q, a in re.findall(r"<summary>(.*?)</summary>\s*<p>(.*?)</p>", page, flags=re.S):
        items.append({
            "@type": "Question",
            "name": html.unescape(re.sub(r"<[^>]+>", "", q)).strip(),
            "acceptedAnswer": {"@type": "Answer",
                               "text": html.unescape(re.sub(r"<[^>]+>", "", a)).strip()},
        })
    if not items:
        sys.exit("FAQ introuvable dans la page")
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items}
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
            + "</script>")


def build():
    page = SRC.read_text(encoding="utf-8")
    page = absolutize(page)
    page = localize_links(page)

    missing = []
    for row in TEXT:
        fr, en = row[0], row[1]
        expected = row[2] if len(row) > 2 else 1
        found = page.count(fr)
        if found != expected:
            missing.append(f"  attendu {expected}, trouve {found} : {fr[:90]}")
            continue
        page = page.replace(fr, en)
    if missing:
        sys.exit("L'accueil francais a change, traduction a revoir :\n" + "\n".join(missing))

    # En-tete : langue, title, descriptions, canonical (les hreflang viennent
    # de l'accueil francais, identiques sur les deux versions)
    head_swaps = [
        (r'<html lang="fr">', '<html lang="en">'),
        (r"<title>.*?</title>", f"<title>{html.escape(TITLE)}</title>"),
        (r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(DESC)}">'),
        (r'<meta property="og:locale" content="fr_FR">',
         '<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="fr_FR">'),
        (r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{SITE}/en/">'),
        (r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{html.escape(TITLE)}">'),
        (r'<meta property="og:description" content="[^"]*">',
         f'<meta property="og:description" content="{html.escape(OG_DESC)}">'),
        (r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{SITE}/en/">'),
        # donnees structurees francaises de l'accueil : remplacees par la FAQ anglaise
        (r'(<!-- seo:head -->.*?)<script type="application/ld\+json">.*?</script>\n?', r'\1'),
    ]
    for pat, new in head_swaps:
        page, n = re.subn(pat, lambda m, new=new: m.expand(new) if "\\1" in new else new, page, count=1, flags=re.S)
        if n != 1:
            sys.exit(f"En-tete : element introuvable : {pat[:80]}")

    page = page.replace("</head>", faq_jsonld(page) + "\n</head>", 1)
    return page


def main():
    page = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != page:
            print("en/index.html n'est pas a jour : lancer python3 tools/en_home.py")
            return 1
        print("en/index.html est a jour.")
        return 0
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"ecrit {OUT.relative_to(ROOT)} ({len(page)} octets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
