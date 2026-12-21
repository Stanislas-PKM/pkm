#!/usr/bin/env python3
"""Blogs traduits (/en/blog/, /es/blog/, /pt/blog/...), appele par sorank_publish.py
apres le blog francais. Langues : celles de tools/langs.py (LIVE) qui ont un habillage
(anglais : tables ci-dessous ; autres : tools/i18n/<code>/blog.json).

SoRank publie en francais. La version anglaise d'un article est sa traduction,
deposee dans <code>/blog/_queue/<id>.json par les crons Harness du topic site-web
(voir tools/translate_pending.py). Format d'une livraison :

  {"lang": "<code>", "translation_of": "<id SoRank de l'article francais>",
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
import langs
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOG = ROOT / "blog"
SITE = "https://vincentcoachpoker.com"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sorank_publish as sp  # noqa: E402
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


CONF_EN = {"chrome": CHROME, "index_chrome": INDEX_CHROME, "index_title": INDEX_TITLE, "index_desc": INDEX_DESC,
           "months": MONTHS, "date": "{m} {d}, {y}", "published": "Published {date}", "updated": " · updated on {date}",
           "home": "Home", "blog": "Blog", "job": "Poker coach"}


def conf(code):
    """Habillage d'une langue, ou None si son blog n'est pas encore prepare."""
    if code == "en":
        return CONF_EN
    p = ROOT / "tools" / "i18n" / code / "blog.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def blog_langs():
    return [c for c in langs.LIVE if c != "fr" and conf(c)]


def blog_dir(code):
    return ROOT / code / "blog"


def esc(s):
    return html.escape(str(s or ""), quote=True)


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).replace("\xa0", " ").strip()


def date_tr(iso, c):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        d = datetime.now()
    return c["date"].format(m=c["months"][d.month - 1], d=d.day, y=d.year)


def iso(d):
    d = str(d or "")
    return d[:19] + "Z" if len(d) >= 19 else d


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def apply(page, table, where):
    for row in table:
        fr, en = row[0], row[1]
        n = row[2] if len(row) > 2 else 1  # None : 0 ou plusieurs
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


def localize_links(page, slug_map, code="en"):
    pmap = langs.path_map(code)
    own = tuple(f"/{c}/" for c in langs.LANGS if c != "fr")
    def repl(m):
        pre, url = m.group(1), m.group(2)
        path = url[len(SITE):] if url.startswith(SITE + "/") else url
        if not path.startswith("/") or path.startswith("/assets/") or path.startswith(own):
            return m.group(0)
        base = re.split(r"[?#]", path)[0]
        rest = path[len(base):]
        mb = re.fullmatch(r"/blog/([^/]+)/", base)
        if base in pmap:
            return f'{pre}href="{pmap[base]}{rest}"'
        if mb and mb.group(1) in slug_map:
            return f'{pre}href="/{code}/blog/{slug_map[mb.group(1)]}/{rest}"'
        if base == "/blog/" and slug_map:
            return f'{pre}href="/{code}/blog/{rest}"'
        tail = "" if "hreflang=" in m.group(0) else ' hreflang="fr"'
        return f'{pre}href="{path}"{tail}'
    return re.sub(r'(<a (?:[^>]*? )?)href="([^"]*)"', repl, page)


def lang_block(alts):
    return "<!-- seo:lang -->\n" + langs.hreflang_lines(alts) + "\n<!-- /seo:lang -->"


def set_lang(page, alts, cur):
    """Pose (ou remplace) le bloc hreflang et le selecteur de langue du menu.
    alts : {langue: chemin} de toutes les versions publiees ; cur : langue de la page."""
    page = re.sub(r"\n?<!-- seo:lang -->.*?<!-- /seo:lang -->", "", page, flags=re.S)
    page = re.sub(r'\n\s*(?:' + LI_RE.pattern + ')', "", page, flags=re.S)
    page = page.replace("</head>", lang_block(alts) + "\n</head>", 1)
    li = lang_li(cur, alts)
    m = re.search(r'(<ul class="nav-menu"[^>]*>.*?)(\n\s*</ul>)', page, re.S)
    if m:
        page = page[:m.end(1)] + "\n      " + li + page[m.end(1):]
    return page


def head_tr(page, title, desc, url, og_type, ld, code="en"):
    L = langs.LANGS[code]
    page = page.replace('<html lang="fr">', f'<html lang="{L["html"]}">', 1)
    page = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', page, count=1)
    page = re.sub(r'\n<meta property="og:[^>]*>|\n<meta name="twitter:card"[^>]*>', "", page)
    og = "\n".join([
        '<meta property="og:site_name" content="Vincent Coach Poker">',
        f'<meta property="og:locale" content="{L["og"]}">',
        '<meta property="og:locale:alternate" content="fr_FR">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:image" content="{esc(ld.pop("_image", OG_DEFAULT))}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"])
    if code != "en":  # textes du quiz et de l'encart du blog (assets/i18n/<code>.js)
        og += f'\n<script src="/assets/i18n/{code}.js?v=1"></script>'
    return page.replace("</head>", og + "\n</head>", 1)


def process_queue(reg, code):
    bdir = blog_dir(code)
    queue = bdir / "_queue"
    changed = False
    for path in sorted(queue.glob("*.json")) if queue.exists() else []:
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"  blog {code} : JSON invalide {path.name} ({exc}), supprime")
            path.unlink()
            continue
        src = str(rec.get("translation_of") or "")
        ok = rec.get("lang") == code and src and rec.get("title") and rec.get("content")
        if not ok:
            print(f"  blog {code} : livraison incomplete {path.name}, ignoree")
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
            print(f"  blog {code} : publie /{code}/blog/{slug}/")
        else:
            entry["updated_at"] = now
            print(f"  blog {code} : met a jour /{code}/blog/{entry['slug']}/")
        for k in ("title", "meta_description", "image_alt", "source_revision"):
            if rec.get(k) is not None:
                entry[k] = rec[k]
        d = bdir / entry["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "content.html").write_text(sp.strip_leading_h1(rec["content"]), encoding="utf-8")
        path.unlink()
        changed = True
    return changed


def write(path, page):
    if not path.exists() or path.read_text(encoding="utf-8") != page:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page, encoding="utf-8")


def run(fr_reg):
    codes = blog_langs()
    state = {}
    for code in codes:
        reg = load(blog_dir(code) / "articles.json")
        process_queue(reg, code)
        # articles francais disparus ou rediriges : la traduction n'est plus reliee
        live = {k: e for k, e in reg.items() if k in fr_reg and not fr_reg[k].get("redirect_to")
                and (blog_dir(code) / e["slug"] / "content.html").exists()}
        state[code] = (reg, live)

    # toutes les versions de chaque article et de l'index
    alts = {}
    for code in codes:
        for k, e in state[code][1].items():
            alts.setdefault(k, {"fr": f"/blog/{fr_reg[k]['slug']}/"})[code] = f"/{code}/blog/{e['slug']}/"
    index_alts = {"fr": "/blog/", **{c: f"/{c}/blog/" for c in codes if state[c][1]}}
    pairs = {}

    for code in codes:
        c = conf(code)
        reg, live = state[code]
        bdir = blog_dir(code)
        slug_map = {fr_reg[k]["slug"]: e["slug"] for k, e in live.items()}
        my_story = langs.PAGES["/mon-parcours/"].get(code, "/mon-parcours/")
        home = langs.PAGES["/"].get(code, "/")
        in_lang = {"en": "en-US", "pt": "pt-BR"}.get(code, code)
        for k, e in live.items():
            fe = fr_reg[k]
            fr_path, path = f"/blog/{fe['slug']}/", f"/{code}/blog/{e['slug']}/"
            url = SITE + path
            fi = dict(fe.get("featured_image") or {})
            if fi:
                fi["alt"] = e.get("image_alt") or ""
            like = {"slug": e["slug"], "title": e["title"], "meta_description": e.get("meta_description", ""),
                    "published_at": e["published_at"], "updated_at": e.get("updated_at"), "featured_image": fi}
            content = (bdir / e["slug"] / "content.html").read_text(encoding="utf-8")
            page = render(sp.render_article, like, content)
            page = apply(page, c["chrome"], path)
            line = c["published"].format(date=date_tr(e["published_at"], c))
            if e.get("updated_at") and e["updated_at"][:10] != e["published_at"][:10]:
                line += c["updated"].format(date=date_tr(e["updated_at"], c))
            page = re.sub(r'<span class="post-date">[^<]*</span>', f'<span class="post-date">{esc(line)}</span>', page, count=1)
            ld = {"@context": "https://schema.org", "@graph": [
                {"@type": "BlogPosting", "headline": clean(e["title"])[:110], "description": e.get("meta_description", ""),
                 "url": url, "mainEntityOfPage": url, "image": fi.get("url") or OG_DEFAULT, "inLanguage": in_lang,
                 "datePublished": iso(e["published_at"]), "dateModified": iso(e.get("updated_at") or e["published_at"]),
                 "author": {**AUTHOR, "url": f"{SITE}{my_story}", "jobTitle": c["job"]},
                 "publisher": {"@id": f"{SITE}/#vincent"}, "translationOfWork": {"@id": SITE + fr_path}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": c["home"], "item": f"{SITE}{home}"},
                    {"@type": "ListItem", "position": 2, "name": c["blog"], "item": f"{SITE}/{code}/blog/"},
                    {"@type": "ListItem", "position": 3, "name": clean(e["title"]), "item": url}]}],
                "_image": fi.get("url") or OG_DEFAULT}
            page = head_tr(page, clean(e["title"]), e.get("meta_description", ""), url, "article", ld, code)
            page = localize_links(page, slug_map, code)
            page = set_lang(page, alts[k], code)
            write(bdir / e["slug"] / "index.html", page)
            pairs.setdefault(fr_path, {})[code] = path

        # index de la langue (seulement s'il y a au moins un article)
        if live:
            title = c["index_title"]
            page = render(sp.render_index, dict(live))
            page = apply(page, c["chrome"], f"/{code}/blog/")
            page = apply(page, c["index_chrome"], f"/{code}/blog/")
            page = re.sub(r"<title>[^<]*</title>", f"<title>{esc(title)} · Vincent Coach Poker</title>", page, count=1)
            page = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(c["index_desc"])}">', page, count=1)
            page = page.replace('href="/blog/', f'href="/{code}/blog/')  # cartes : slugs traduits
            ld = {"@context": "https://schema.org", "@type": "Blog", "name": title, "url": f"{SITE}/{code}/blog/",
                  "inLanguage": in_lang, "author": {"@id": f"{SITE}/#vincent"}}
            page = head_tr(page, f"{title} · Vincent Coach Poker", c["index_desc"], f"{SITE}/{code}/blog/", "website", ld, code)
            page = localize_links(page, slug_map, code)
            page = set_lang(page, index_alts, code)
            write(bdir / "index.html", page)
            pairs.setdefault("/blog/", {})[code] = f"/{code}/blog/"

        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "articles.json").write_text(json.dumps(reg, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"blog {code} : {len(live)} article(s)")

    # articles et index francais : hreflang et selecteur de toutes les versions
    for k, a in alts.items():
        f = BLOG / fr_reg[k]["slug"] / "index.html"
        if f.exists():
            s = f.read_text(encoding="utf-8")
            t = set_lang(s, a, "fr")
            if t != s:
                f.write_text(t, encoding="utf-8")
    if len(index_alts) > 1:
        f = BLOG / "index.html"
        f.write_text(set_lang(f.read_text(encoding="utf-8"), index_alts, "fr"), encoding="utf-8")
    return pairs


if __name__ == "__main__":
    run(sp.load_registry())
