"""Registre des langues du site (21/12).

Ajouter une langue (allemand, italien...) :
  1. une entree dans LANGS (codes, locale, nom), puis l'ajouter a LIVE quand elle est prete ;
  2. ses chemins dans PAGES (slugs traduits) ;
  3. les traductions : tools/i18n/<code>/<page>.json (python3 tools/i18n_build.py --extract <code>),
     les textes du quiz et des formulaires : assets/i18n/<code>.js ;
  4. python3 tools/i18n_build.py <code>, puis python3 tools/en_pages.py && python3 tools/en_home.py
     (hreflang et selecteur de toutes les pages) ;
  5. le relais des leads (/root/apps/pkm-lead-relay/server.js, LANGS et GUIDES) et les guides PDF.
L'anglais garde ses scripts historiques (en_home.py, en_pages.py, en_blog.py) ; les autres
langues passent par i18n_build.py. Hreflang, selecteur de langue et sitemap lisent tous ce fichier.
"""
import re

SITE = "https://vincentcoachpoker.com"

LANGS = {
    "fr": {"hreflang": "fr", "html": "fr", "og": "fr_FR", "name": "Français", "short": "FR", "flag": "fr"},
    "en": {"hreflang": "en", "html": "en", "og": "en_US", "name": "English", "short": "EN", "flag": "gb"},
    "es": {"hreflang": "es", "html": "es", "og": "es_ES", "name": "Español", "short": "ES", "flag": "es"},
    "pt": {"hreflang": "pt-BR", "html": "pt-BR", "og": "pt_BR", "name": "Português", "short": "PT", "flag": "br"},
}
# langues publiees (selecteur, hreflang, sitemap), dans l'ordre d'affichage
LIVE = ["fr", "en", "es", "pt"]

# page francaise -> chemin dans chaque langue
PAGES = {
    "/": {"en": "/en/", "es": "/es/", "pt": "/pt/"},
    "/mon-parcours/": {"en": "/en/my-story/", "es": "/es/mi-historia/", "pt": "/pt/minha-historia/"},
    "/temoignages/": {"en": "/en/testimonials/", "es": "/es/testimonios/", "pt": "/pt/depoimentos/"},
    "/guide-7-fuites/": {"en": "/en/poker-leaks-guide/", "es": "/es/guia-fugas-poker/", "pt": "/pt/guia-leaks-poker/"},
    "/diagnostic/": {"en": "/en/diagnostic/", "es": "/es/diagnostico/", "pt": "/pt/diagnostico/"},
    "/la-salle-du-temps/": {"en": "/en/poker-coaching/", "es": "/es/coaching-poker/", "pt": "/pt/coaching-poker/"},
}


def alternates(fr_path, live=None):
    """{langue: chemin} des versions publiees d'une page fixe (francais compris)."""
    live = live or LIVE
    out = {"fr": fr_path}
    for code in live:
        if code != "fr" and code in PAGES.get(fr_path, {}):
            out[code] = PAGES[fr_path][code]
    return out


def path_map(code):
    """{chemin francais: chemin dans la langue} pour les pages fixes."""
    return {fr: m[code] for fr, m in PAGES.items() if code in m}


def hreflang_lines(alts):
    lines = [f'<link rel="alternate" hreflang="{LANGS[c]["hreflang"]}" href="{SITE}{p}">'
             for c in LIVE for p in [alts.get(c)] if p]
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}{alts["fr"]}">')
    return "\n".join(lines)


def set_hreflang(page, alts):
    """Remplace les liens hreflang de l'en-tete (hors bloc seo:lang des articles)."""
    block = hreflang_lines(alts)
    page = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]*">\n?', "", page)
    anchor = "<!-- /seo:head -->" if "<!-- /seo:head -->" in page else None
    if anchor:
        return page.replace(anchor, anchor + "\n" + block, 1)
    return page.replace("</head>", block + "\n</head>", 1)


def set_switch(page, cur, alts):
    """Remplace (ou ajoute en fin de menu) le selecteur de langue."""
    from lang_switch import LI_RE, li
    new = li(cur, alts)
    page, n = re.subn(r'\n(\s*)(?:' + LI_RE.pattern + ')', lambda m: "\n" + m.group(1) + new, page, count=1, flags=re.S)
    if n:
        return page
    m = re.search(r'(<ul class="nav-menu"[^>]*>.*?)(\n(\s*)</ul>)', page, re.S)
    if not m:
        return page
    ind = re.search(r"\n(\s*)<li>", m.group(1))
    return page[:m.end(1)] + f"\n{ind.group(1) if ind else '      '}{new}" + page[m.end(1):]
