#!/usr/bin/env python3
"""Genere les pages fixes en anglais (/en/...) a partir des pages francaises.

La structure HTML reste celle de la page francaise : seuls les textes changent.
Chaque texte visible (noeud texte, alt, title, aria-label, placeholder, meta
description et og, chaines du JSON-LD) est cherche dans le fichier de
traduction tools/i18n/<page>.json, une liste de {"fr": ..., "en": ...}.

- Si un texte francais n'a pas de traduction, le script s'arrete et le nomme :
  la page francaise a change, la traduction est a completer
  (python3 tools/en_pages.py --extract ajoute les textes manquants au JSON,
  avec "en" vide, a remplir).
- Les pages francaises recoivent les hreflang fr/en/x-default et le lien
  « English » du menu ; leurs textes, title et H1 ne sont jamais modifies.

L'accueil a son propre script (tools/en_home.py), qui lit EN_PATHS ici.

Usage : python3 tools/en_pages.py             ecrit les pages anglaises
        python3 tools/en_pages.py --extract   complete les JSON de traduction
        python3 tools/en_pages.py --check     verifie sans ecrire (code 1)
"""

import html
import json
import re
from lang_switch import LI_RE, li as lang_li
import sys
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
I18N = ROOT / "tools" / "i18n"
SITE = "https://vincentcoachpoker.com"

# page francaise -> page anglaise (slugs anglais). Garder en phase avec
# ALTERNATES dans tools/sorank_publish.py (verifie par --check).
PAGES = {
    "/mon-parcours/": "/en/my-story/",
    "/temoignages/": "/en/testimonials/",
    "/guide-7-fuites/": "/en/poker-leaks-guide/",
    "/diagnostic/": "/en/diagnostic/",
    "/la-salle-du-temps/": "/en/poker-coaching/",
}
EN_PATHS = {"/": "/en/", **PAGES}

# Retouches propres a la version anglaise (decision de Vincent du 19/12 : aucun appel
# avec les inscrits anglais). Chaque motif doit etre trouve, sinon le script s'arrete.
EN_PATCHES = {
    "/guide-7-fuites/": [
        # pas de telephone : il ne servait qu'a la reservation de l'appel
        (r'\n\s*<label>Phone <span class="opt">[^<]*</span><input type="tel"[^>]*></label>', ""),
        # fin du formulaire : le diagnostic a la place de la reservation
        (r'<a class="btn" id="book-btn" href="[^"]*" target="_blank" rel="noopener">',
         '<a class="btn" id="book-btn" href="/en/diagnostic/">'),
    ],
}

TOKEN = re.compile(r"(<!--.*?-->|<script\b[^>]*>.*?</script>|<style\b.*?</style>|<[^>]+>)", re.S)
ATTRS = re.compile(r'\b(alt|title|aria-label|placeholder)="([^"]*)"')
META = re.compile(r'(<meta (?:name|property)="(?:description|og:title|og:description|twitter:title|twitter:description)" content=")([^"]*)(")')
LETTER = re.compile(r"[A-Za-zÀ-ÿ]")


def fr_file(path):
    return ROOT / path.strip("/") / "index.html"


def en_file(path):
    return ROOT / path.strip("/") / "index.html"


def json_strings(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("@context", "@type", "@id", "url", "item", "image", "sameAs", "logo"):
                continue
            json_strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            json_strings(v, out)
    elif isinstance(obj, str) and LETTER.search(obj) and not obj.startswith("http"):
        out.append(obj)


def segments(page):
    """Textes a traduire, dans l'ordre de la page."""
    out = []
    for tok in TOKEN.split(page):
        if not tok:
            continue
        if tok.startswith("<script") and "application/ld+json" in tok[:80]:
            body = re.sub(r"^<script[^>]*>|</script>$", "", tok)
            json_strings(json.loads(body), out)
        elif tok.startswith("<!--") or tok.startswith("<script") or tok.startswith("<style"):
            continue
        elif tok.startswith("<"):
            out += [v for _, v in ATTRS.findall(tok) if LETTER.search(v)]
            m = META.search(tok)
            if m and LETTER.search(m.group(2)):
                out.append(m.group(2))
        elif tok.strip() and LETTER.search(tok):
            out.append(tok.strip())
    seen, uniq = set(), []
    for s in out:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    return uniq


def load(name):
    p = I18N / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def name_of(path):
    return path.strip("/")


def localize_url(url, base):
    """Chemin absolu ; vers la page anglaise si elle existe, sinon la francaise."""
    if re.match(r"(https?:|mailto:|tel:|#|data:)", url):
        if url.startswith(SITE + "/"):
            path = url[len(SITE):]
            return SITE + EN_PATHS.get(path, path), path in EN_PATHS
        return url, True
    absu = urljoin(SITE + base, url)[len(SITE):]
    path = re.split(r"[?#]", absu)[0]
    if path in EN_PATHS:
        return EN_PATHS[path] + absu[len(path):], True
    return absu, path.startswith("/assets/") or path.startswith("/favicon") or path.startswith("/en/")


def hreflang_block(fr_path, en_path):
    return (f'<link rel="alternate" hreflang="fr" href="{SITE}{fr_path}">\n'
            f'<link rel="alternate" hreflang="en" href="{SITE}{en_path}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}{fr_path}">')


def add_hreflang(page, fr_path, en_path):
    block = hreflang_block(fr_path, en_path)
    page = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]*">\n?', "", page)
    anchor = "<!-- /seo:head -->" if "<!-- /seo:head -->" in page else "</head>"
    if anchor == "</head>":
        return page.replace("</head>", block + "\n</head>", 1)
    return page.replace(anchor, anchor + "\n" + block, 1)


def add_switch(page, cur, other_href):
    """Selecteur FR | EN (tools/lang_switch.py) en fin de menu, l'ancien retire."""
    li = lang_li(cur, other_href)
    page = re.sub(r'\n\s*(?:' + LI_RE.pattern + ')', "", page, flags=re.S)
    m = re.search(r'(<ul class="nav-menu"[^>]*>.*?)(\n(\s*)</ul>)', page, re.S)
    if not m:
        return page
    indent = re.search(r"\n(\s*)<li>", m.group(1))
    ind = indent.group(1) if indent else "      "
    return page[:m.end(1)] + f"\n{ind}{li}" + page[m.end(1):]


def french_page(fr_path, en_path):
    page = fr_file(fr_path).read_text(encoding="utf-8")
    page = add_hreflang(page, fr_path, en_path)
    return add_switch(page, "fr", en_path)


def english_page(fr_path, en_path):
    name = name_of(fr_path)
    table = {r["fr"]: r["en"] for r in load(name)}
    page = french_page(fr_path, en_path)
    # le selecteur de langue n'est pas traduit : mis de cote puis remplace par la version EN
    page = LI_RE.sub("<!--lang-sw-->", page)
    missing = [s for s in segments(page) if not table.get(s)]
    if missing:
        sys.exit(f"{fr_path} : {len(missing)} texte(s) sans traduction dans tools/i18n/{name}.json "
                 "(lancer --extract puis remplir) :\n" + "\n".join("  " + m[:90] for m in missing[:15]))

    def tr_json(obj):
        if isinstance(obj, dict):
            return {k: (tr_json(v) if k not in ("@context", "@type", "@id") else v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [tr_json(v) for v in obj]
        if isinstance(obj, str):
            if obj.startswith(SITE):
                return localize_url(obj, fr_path)[0]
            return table.get(obj, obj)
        return obj

    out = []
    for tok in TOKEN.split(page):
        if not tok:
            continue
        if tok.startswith("<script") and "application/ld+json" in tok[:80]:
            head = re.match(r"<script[^>]*>", tok).group(0)
            body = tok[len(head):-len("</script>")]
            data = tr_json(json.loads(body))
            out.append(head + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>")
        elif tok.startswith("<!--") or tok.startswith("<script") or tok.startswith("<style"):
            out.append(tok)
        elif tok.startswith("<"):
            tok = ATTRS.sub(lambda m: f'{m.group(1)}="{table.get(m.group(2), m.group(2))}"', tok)
            tok = META.sub(lambda m: m.group(1) + table.get(m.group(2), m.group(2)) + m.group(3), tok)
            if re.match(r"<(a|link|img|source|script|iframe|form)\b", tok) and not tok.startswith('<link rel="alternate"'):
                tok = rewrite_links(tok, fr_path)
            out.append(tok)
        elif tok.strip() and LETTER.search(tok):
            s = tok.strip()
            lead, trail = tok[:len(tok) - len(tok.lstrip())], tok[len(tok.rstrip()):]
            out.append(lead + table[s] + trail)
        else:
            out.append(tok)
    page = "".join(out)

    swaps = [('<html lang="fr">', '<html lang="en">'),
             ('<meta property="og:locale" content="fr_FR">',
              '<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="fr_FR">')]
    for old, new in swaps:
        page = page.replace(old, new, 1)
    # canonical et og:url : la page anglaise elle-meme
    page = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{SITE}{en_path}">', page)
    page = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{SITE}{en_path}">', page)
    if '<link rel="canonical"' not in page:
        page = page.replace('<link rel="alternate" hreflang="fr"',
                            f'<link rel="canonical" href="{SITE}{en_path}">\n<link rel="alternate" hreflang="fr"', 1)
    # lien de langue : « Français » vers la page francaise
    page = page.replace("<!--lang-sw-->", lang_li("en", fr_path))
    # hreflang : les trois lignes restent identiques a la page francaise
    page = re.sub(r'(<link rel="alternate" hreflang="(?:fr|x-default)" href=")[^"]*(">)',
                  lambda m: m.group(1) + SITE + fr_path + m.group(2), page)
    page = re.sub(r'(<link rel="alternate" hreflang="en" href=")[^"]*(">)',
                  lambda m: m.group(1) + SITE + en_path + m.group(2), page)
    for pat, rep in EN_PATCHES.get(fr_path, []):
        page, n = re.subn(pat, rep, page, count=1)
        if not n:
            sys.exit(f"{en_path} : retouche anglaise introuvable ({pat[:60]}) : la page francaise a change")
    return page


def rewrite_links(tok, base):
    def one(m):
        attr, val = m.group(1), m.group(2)
        if attr == "srcset":
            parts = []
            for p in val.split(","):
                p = p.strip()
                u, _, w = p.partition(" ")
                parts.append((localize_url(u, base)[0] + (" " + w if w else "")))
            return f'{attr}="{", ".join(parts)}"'
        new, same_lang = localize_url(val, base)
        res = f'{attr}="{new}"'
        if attr == "href" and tok.startswith("<a") and not same_lang and "hreflang=" not in tok:
            res += ' hreflang="fr"'
        return res
    return re.sub(r'\b(href|src|srcset|action)="([^"]*)"', one, tok)


def extract():
    I18N.mkdir(exist_ok=True)
    for fr_path, en_path in PAGES.items():
        name = name_of(fr_path)
        rows = load(name)
        known = {r["fr"] for r in rows}
        new = [s for s in segments(french_page(fr_path, en_path)) if s not in known]
        rows += [{"fr": s, "en": ""} for s in new]
        (I18N / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        empty = sum(1 for r in rows if not r["en"])
        print(f"tools/i18n/{name}.json : {len(new)} ajout(s), {empty} a traduire")


def main():
    if "--extract" in sys.argv:
        extract()
        return 0
    check = "--check" in sys.argv
    sys.path.insert(0, str(ROOT / "tools"))
    stale = []
    for fr_path, en_path in PAGES.items():
        fr = french_page(fr_path, en_path)
        en = english_page(fr_path, en_path)
        for f, content in ((fr_file(fr_path), fr), (en_file(en_path), en)):
            if not f.exists() or f.read_text(encoding="utf-8") != content:
                stale.append(str(f.relative_to(ROOT)))
                if not check:
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(content, encoding="utf-8")
    src = (ROOT / "tools" / "sorank_publish.py").read_text(encoding="utf-8")
    for fr_path, en_path in EN_PATHS.items():
        if f'"{fr_path}": "{en_path}"' not in src:
            print(f"ALTERNATES (tools/sorank_publish.py) : ligne manquante {fr_path} -> {en_path}")
            if check:
                return 1
    if check:
        if stale:
            print("pas a jour : " + ", ".join(stale))
            return 1
        print("pages anglaises a jour.")
        return 0
    print("ecrit : " + (", ".join(stale) if stale else "rien (deja a jour)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
