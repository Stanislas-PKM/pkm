#!/usr/bin/env python3
"""Blog anglais (/en/blog/), appele par sorank_publish.py apres le blog francais.

SoRank publie en francais. La version anglaise d'un article est sa traduction,
deposee dans en/blog/_queue/<id>.json par le cron Harness du topic site-web
(voir tools/translate_pending.py). Format d'une livraison :

  {"lang": "en", "translation_of": "<id SoRank de l'article francais>",
   "source_revision": "<revision francaise traduite>",
   "slug": "slug-anglais", "title": "...", "meta_description": "...",
   "image_alt": "...", "content": "<p>... HTML de l'article ...</p>"}

Ce module :
- range les livraisons dans en/blog/articles.json (cle = id SoRank) et ecrit
  en/blog/<slug>/index.html (gabarit du blog francais, habillage traduit) ;
- ecrit l'index en/blog/index.html ;
- pose sur chaque paire les hreflang fr/en/x-default (identiques des deux
  cotes, x-default = francais) et le lien de langue du menu ;
- renvoie les paires {chemin francais: chemin anglais} pour le sitemap.
Rien n'est modifie dans le texte des articles francais.
"""

import html
import json
import re
from lang_switch import LI_RE, li as lang_li
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOG = ROOT / "blog"
EN_BLOG = ROOT / "en" / "blog"
EN_QUEUE = EN_BLOG / "_queue"
EN_REGISTRY = EN_BLOG / "articles.json"
SITE = "https://vincentcoachpoker.com"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sorank_publish as sp  # noqa: E402
from en_pages import EN_PATHS  # noqa: E402
from seo_enrich import AUTHOR, OG_DEFAULT  # noqa: E402

# Habillage du gabarit francais -> anglais. Chaque ligne doit etre trouvee :
# si le gabarit de sorank_publish.py change, le script s'arrete et la nomme.
CHROME = [
    ('aria-label="Ouvrir le menu"', 'aria-label="Open the menu"'),
    ('>Accueil</a>', '>Home</a>', 2),
    ('>Mon parcours</a>', '>My story</a>', 2),
    ('>Témoignages</a>', '>Testimonials</a>', 2),
    ('>La Salle du Temps</a>', '>The Time Chamber</a>', 2),
    ('>Articles</a>', '>Blog</a>', 2),
    ('>Diagnostic offert</a>', '>Free diagnostic</a>'),
    ('>Découvrir la chaîne YouTube</a>', '>Visit the YouTube channel (in French)</a>', None),
    ("Ma mission, aider les joueurs de poker à générer un revenu régulier et durable aux tables grâce à la méthode de L'Équation 3D.",
     "My mission: helping poker players build a steady, lasting income at the tables with the 3D Equation method."),
    ('<h3>Réseaux</h3>', '<h3>Social</h3>'),
    ('<h3>Liens</h3>', '<h3>Links</h3>'),
    ('data-seo="coaching">Coaching poker</a>', 'data-seo="coaching">Poker coaching</a>'),
    ('>Guide des 7 fuites</a>', '>The 7 leaks guide</a>'),
    ('>CGV</a>', '>Terms of sale (French)</a>'),
    ('>Mentions légales</a>', '>Legal notice (French)</a>'),
    ('>Faire le diagnostic offert</a>', '>Take the free diagnostic</a>', None),
    ('Quelle fuite te coûte le plus cher&nbsp;?', 'Which leak is costing you the most?'),
    ("Le diagnostic offert en 9 questions&nbsp;: ta fuite n°1 tout de suite, puis le guide des 7 fuites et un audit avec Vincent.",
     "The free 9-question diagnostic: see your #1 leak right away, then get your full ranking and the 7 leaks guide."),
]
INDEX_CHROME = [
    ('alt="Vincent, coach poker, souriant à une table de poker"', 'alt="Vincent, poker coach, smiling at a poker table"'),
    ('<h1>Le blog</h1>', '<h1>The blog</h1>'),
    ('Stratégie, mental, bankroll : tout pour progresser vers la rentabilité.',
     'Strategy, mindset, bankroll: everything you need to become a winning player.'),
    ('Rédigé par Vincent Coach Poker', 'Written by Vincent Coach Poker', None),
]
INDEX_TITLE = "Poker strategy blog"
INDEX_DESC = "Strategy, mindset and bankroll: articles by Vincent Coach Poker to help you become a winning poker player."


def esc(s):
    return html.escape(str(s or ""), quote=True)


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).replace("\xa0", " ").strip()


def date_en(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        d = datetime.now()
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def iso(d):
    d = str(d or "")
    return d[:19] + "Z" if len(d) >= 19 else d


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def apply(page, table, where):
    for row in table:
        fr, en = row[0], row[1]
        n = row[2] if len(row) > 2 else 1
        found = page.count(fr)
        if (n is None and not found) or (n is not None and found != n):
            sys.exit(f"en_blog ({where}) : attendu {n}, trouve {found} : {fr[:80]}")
        page = page.replace(fr, en)
    return page


def render(fn, *args):
    """Rend avec le gabarit francais, sans les espaces insecables francaises."""
    keep = sp.fr
    sp.fr = sp.esc
    try:
        return fn(*args)
    finally:
        sp.fr = keep


def localize_links(page, slug_map):
    def repl(m):
        pre, url = m.group(1), m.group(2)
        path = url[len(SITE):] if url.startswith(SITE + "/") else url
        if not path.startswith("/") or path.startswith("/assets/") or path.startswith("/en/"):
            return m.group(0)
        base = re.split(r"[?#]", path)[0]
        rest = path[len(base):]
        mb = re.fullmatch(r"/blog/([^/]+)/", base)
        if base in EN_PATHS:
            return f'{pre}href="{EN_PATHS[base]}{rest}"'
        if mb and mb.group(1) in slug_map:
            return f'{pre}href="/en/blog/{slug_map[mb.group(1)]}/{rest}"'
        if base == "/blog/" and slug_map:
            return f'{pre}href="/en/blog/{rest}"'
        tail = "" if "hreflang=" in m.group(0) else ' hreflang="fr"'
        return f'{pre}href="{path}"{tail}'
    return re.sub(r'(<a (?:[^>]*? )?)href="([^"]*)"', repl, page)


def lang_block(fr_path, en_path):
    return ("<!-- seo:lang -->\n"
            f'<link rel="alternate" hreflang="fr" href="{SITE}{fr_path}">\n'
            f'<link rel="alternate" hreflang="en" href="{SITE}{en_path}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}{fr_path}">\n'
            "<!-- /seo:lang -->")


def set_lang(page, fr_path, en_path, switch_href, switch_label, switch_lang):
    """Pose (ou remplace) le bloc hreflang et le lien de langue du menu."""
    page = re.sub(r"\n?<!-- seo:lang -->.*?<!-- /seo:lang -->", "", page, flags=re.S)
    page = re.sub(r'\n\s*(?:' + LI_RE.pattern + ')', "", page, flags=re.S)
    page = page.replace("</head>", lang_block(fr_path, en_path) + "\n</head>", 1)
    li = lang_li("en" if switch_lang == "fr" else "fr", {"fr": fr_path, "en": en_path})
    m = re.search(r'(<ul class="nav-menu"[^>]*>.*?)(\n\s*</ul>)', page, re.S)
    if m:
        page = page[:m.end(1)] + "\n      " + li + page[m.end(1):]
    return page


def head_en(page, title, desc, url, og_type, ld):
    page = page.replace('<html lang="fr">', '<html lang="en">', 1)
    page = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', page, count=1)
    page = re.sub(r'\n<meta property="og:[^>]*>|\n<meta name="twitter:card"[^>]*>', "", page)
    og = "\n".join([
        '<meta property="og:site_name" content="Vincent Coach Poker">',
        '<meta property="og:locale" content="en_US">',
        '<meta property="og:locale:alternate" content="fr_FR">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:image" content="{esc(ld.pop("_image", OG_DEFAULT))}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"])
    return page.replace("</head>", og + "\n</head>", 1)


def process_queue(reg):
    changed = False
    for path in sorted(EN_QUEUE.glob("*.json")) if EN_QUEUE.exists() else []:
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"  en_blog : JSON invalide {path.name} ({exc}), supprime")
            path.unlink()
            continue
        src = str(rec.get("translation_of") or "")
        ok = rec.get("lang") == "en" and src and rec.get("title") and rec.get("content")
        if not ok:
            print(f"  en_blog : livraison incomplete {path.name}, ignoree")
            path.unlink()
            continue
        entry = reg.get(src)
        now = datetime.utcnow().isoformat() + "Z"
        if entry is None:
            taken = {e["slug"] for k, e in reg.items() if k != src}
            slug = base = sp.slugify(rec.get("slug") or rec["title"])
            n = 2
            while slug in taken:
                slug, n = f"{base}-{n}", n + 1
            entry = reg[src] = {"slug": slug, "published_at": now}
            print(f"  en_blog : publie /en/blog/{slug}/")
        else:
            entry["updated_at"] = now
            print(f"  en_blog : met a jour /en/blog/{entry['slug']}/")
        for k in ("title", "meta_description", "image_alt", "source_revision"):
            if rec.get(k) is not None:
                entry[k] = rec[k]
        d = EN_BLOG / entry["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "content.html").write_text(sp.strip_leading_h1(rec["content"]), encoding="utf-8")
        path.unlink()
        changed = True
    return changed


def run(fr_reg):
    reg = load(EN_REGISTRY)
    process_queue(reg)
    # articles francais disparus ou redirigés : la traduction n'est plus reliee
    live = {k: e for k, e in reg.items() if k in fr_reg and not fr_reg[k].get("redirect_to")
            and (EN_BLOG / e["slug"] / "content.html").exists()}
    slug_map = {fr_reg[k]["slug"]: e["slug"] for k, e in live.items()}
    pairs = {}

    for k, e in live.items():
        fe = fr_reg[k]
        fr_path, en_path = f"/blog/{fe['slug']}/", f"/en/blog/{e['slug']}/"
        url = SITE + en_path
        fi = dict(fe.get("featured_image") or {})
        if fi:
            fi["alt"] = e.get("image_alt") or ""
        like = {"slug": e["slug"], "title": e["title"], "meta_description": e.get("meta_description", ""),
                "published_at": e["published_at"], "updated_at": e.get("updated_at"), "featured_image": fi}
        content = (EN_BLOG / e["slug"] / "content.html").read_text(encoding="utf-8")
        page = render(sp.render_article, like, content)
        page = apply(page, CHROME, en_path)
        line = f"Published {date_en(e['published_at'])}"
        if e.get("updated_at") and e["updated_at"][:10] != e["published_at"][:10]:
            line += f" · updated on {date_en(e['updated_at'])}"
        page = re.sub(r'<span class="post-date">[^<]*</span>', f'<span class="post-date">{esc(line)}</span>', page, count=1)
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "BlogPosting", "headline": clean(e["title"])[:110], "description": e.get("meta_description", ""),
             "url": url, "mainEntityOfPage": url, "image": fi.get("url") or OG_DEFAULT, "inLanguage": "en-US",
             "datePublished": iso(e["published_at"]), "dateModified": iso(e.get("updated_at") or e["published_at"]),
             "author": {**AUTHOR, "url": f"{SITE}/en/my-story/", "jobTitle": "Poker coach"},
             "publisher": {"@id": f"{SITE}/#vincent"}, "translationOfWork": {"@id": SITE + fr_path}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/en/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/en/blog/"},
                {"@type": "ListItem", "position": 3, "name": clean(e["title"]), "item": url}]}],
            "_image": fi.get("url") or OG_DEFAULT}
        page = head_en(page, clean(e["title"]), e.get("meta_description", ""), url, "article", ld)
        page = localize_links(page, slug_map)
        page = set_lang(page, fr_path, en_path, fr_path, "Français", "fr")
        out = EN_BLOG / e["slug"] / "index.html"
        if not out.exists() or out.read_text(encoding="utf-8") != page:
            out.write_text(page, encoding="utf-8")
        fr_file = BLOG / fe["slug"] / "index.html"
        if fr_file.exists():
            s = fr_file.read_text(encoding="utf-8")
            t = set_lang(s, fr_path, en_path, en_path, "English", "en")
            if t != s:
                fr_file.write_text(t, encoding="utf-8")
        pairs[fr_path] = en_path

    # index anglais (seulement s'il y a au moins un article)
    entries = {k: {**e, "slug": e["slug"]} for k, e in live.items()}
    if entries:
        page = render(sp.render_index, entries)
        page = apply(page, CHROME, "/en/blog/")
        page = apply(page, INDEX_CHROME, "/en/blog/")
        page = re.sub(r"<title>[^<]*</title>", f"<title>{esc(INDEX_TITLE)} · Vincent Coach Poker</title>", page, count=1)
        page = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(INDEX_DESC)}">', page, count=1)
        page = page.replace('href="/blog/', 'href="/en/blog/')  # cartes : slugs anglais
        ld = {"@context": "https://schema.org", "@type": "Blog", "name": INDEX_TITLE, "url": f"{SITE}/en/blog/",
              "inLanguage": "en-US", "author": {"@id": f"{SITE}/#vincent"}}
        page = head_en(page, f"{INDEX_TITLE} · Vincent Coach Poker", INDEX_DESC, f"{SITE}/en/blog/", "website", ld)
        page = localize_links(page, slug_map)
        page = set_lang(page, "/blog/", "/en/blog/", "/blog/", "Français", "fr")
        (EN_BLOG / "index.html").write_text(page, encoding="utf-8")
        fr_index = BLOG / "index.html"
        s = fr_index.read_text(encoding="utf-8")
        fr_index.write_text(set_lang(s, "/blog/", "/en/blog/", "/en/blog/", "English", "en"), encoding="utf-8")
        pairs["/blog/"] = "/en/blog/"

    EN_BLOG.mkdir(parents=True, exist_ok=True)
    EN_REGISTRY.write_text(json.dumps(reg, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"en_blog : {len(live)} article(s) anglais")
    return pairs


if __name__ == "__main__":
    run(sp.load_registry())
