#!/usr/bin/env python3
"""Genere les pages fixes du site dans une langue (espagnol, portugais, et toute
langue ajoutee plus tard dans tools/langs.py) a partir des pages francaises.

Meme principe que tools/en_pages.py : la structure HTML reste celle de la page
francaise, chaque texte visible (noeud texte, alt, title, aria-label, placeholder,
meta description et og, chaines du JSON-LD) est cherche dans
tools/i18n/<code>/<page>.json, une liste de {"fr": ..., "en": ..., "<code>": ...}
(la colonne "en" sert de reference : version adaptee, sans appel).

Hors francais il n'y a aucun appel avec les inscrits (decision du 19/12) : les
retouches NOCALL retirent le telephone et la reservation avant la traduction.

Le script pose aussi les hreflang et le selecteur de langue de l'accueil francais.

Usage : python3 tools/i18n_build.py es pt            ecrit les pages de ces langues
        python3 tools/i18n_build.py --extract es     complete les JSON (textes a traduire vides)
        python3 tools/i18n_build.py --check es pt    verifie sans ecrire (code 1)
Sans code de langue : toutes les langues de LIVE sauf fr et en.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import langs  # noqa: E402
from lang_switch import LI_RE, li as lang_li  # noqa: E402
from en_pages import TOKEN, ATTRS, META, LETTER, segments  # noqa: E402
from en_home import faq_jsonld  # noqa: E402
from urllib.parse import urljoin  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
I18N = ROOT / "tools" / "i18n"
SITE = langs.SITE
JS_VERSION = 1  # assets/i18n/<code>.js?v=

# Retouches avant traduction (motifs francais) : pas de telephone ni de reservation.
NOCALL = {
    "/guide-7-fuites/": [
        (r'\n\s*<label>Téléphone <span class="opt">[^<]*</span><input type="tel"[^>]*></label>', lambda c: ""),
        (r'<a class="btn" id="book-btn" href="[^"]*" target="_blank" rel="noopener">',
         lambda c: f'<a class="btn" id="book-btn" href="{langs.PAGES["/diagnostic/"][c]}">'),
    ],
}


def page_file(path):
    return ROOT / path.strip("/") / "index.html"


def name_of(fr_path):
    return fr_path.strip("/") or "accueil"


def en_ref(fr_path):
    """Traductions anglaises existantes (reference pour les traducteurs)."""
    if fr_path == "/":
        return home_en_ref()
    p = I18N / f"{name_of(fr_path)}.json"
    if not p.exists():
        return {}
    return {r["fr"]: r["en"] for r in json.loads(p.read_text(encoding="utf-8"))}


def home_en_ref():
    """Accueil : reference anglaise tiree de la table TEXT de en_home.py (fragments HTML ;
    « ≈ » = fragment plus large que le texte, a decouper)."""
    import en_home
    strip = lambda x: " ".join(re.sub(r"<[^>]+>", " ", x).split())  # noqa: E731
    out = {en_home.TITLE: None}
    page = page_file("/").read_text(encoding="utf-8")
    ref = {}
    for s in segments(page):
        for row in en_home.TEXT:
            if s in row[0]:
                ref[s] = strip(row[1]) if strip(row[0]) == " ".join(s.split()) else "≈ " + row[1]
                break
    m = re.search(r"<title>(.*?)</title>", page)
    if m:
        ref[m.group(1)] = en_home.TITLE
    m = re.search(r'<meta name="description" content="([^"]*)"', page)
    if m:
        ref[m.group(1)] = en_home.DESC
    m = re.search(r'<meta property="og:description" content="([^"]*)"', page)
    if m:
        ref[m.group(1)] = en_home.OG_DESC
    for s in ("Vincent Coach Poker", "Instagram", "© 2026 Vincent Coach Poker"):
        ref[s] = s
    del out
    return ref


def load(code, fr_path):
    p = I18N / code / f"{name_of(fr_path)}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def source_page(fr_path, code):
    """Page francaise prete a traduire : selecteur mis de cote, retouches NOCALL."""
    page = page_file(fr_path).read_text(encoding="utf-8")
    page = LI_RE.sub("<!--lang-sw-->", page)
    if fr_path == "/":
        # donnees structurees de l'accueil francais : remplacees par la FAQ traduite
        page, n = re.subn(r'(<!-- seo:head -->.*?)<script type="application/ld\+json">.*?</script>\n?',
                          r"\1", page, count=1, flags=re.S)
        if not n:
            sys.exit("accueil : JSON-LD de seo:head introuvable")
    for pat, rep in NOCALL.get(fr_path, []):
        page, n = re.subn(pat, lambda m: rep(code), page, count=1)
        if not n:
            sys.exit(f"{fr_path} : retouche NOCALL introuvable ({pat[:60]}) : la page francaise a change")
    return page


def localize_url(url, base, pmap):
    if re.match(r"(https?:|mailto:|tel:|#|data:)", url):
        if url.startswith(SITE + "/"):
            path = url[len(SITE):]
            return SITE + pmap.get(path, path), path in pmap
        return url, True
    absu = urljoin(SITE + base, url)[len(SITE):]
    path = re.split(r"[?#]", absu)[0]
    if path in pmap:
        return pmap[path] + absu[len(path):], True
    own = any(path.startswith(p) for p in ("/assets/", "/favicon", "/" + pmap["/"].strip("/") + "/"))
    return absu, own


def rewrite_links(tok, base, pmap):
    def one(m):
        attr, val = m.group(1), m.group(2)
        if attr == "srcset":
            parts = []
            for p in val.split(","):
                u, _, w = p.strip().partition(" ")
                parts.append(localize_url(u, base, pmap)[0] + (" " + w if w else ""))
            return f'{attr}="{", ".join(parts)}"'
        new, same = localize_url(val, base, pmap)
        res = f'{attr}="{new}"'
        if attr == "href" and tok.startswith("<a") and not same and "hreflang=" not in tok:
            res += ' hreflang="fr"'
        return res
    return re.sub(r'\b(href|src|srcset|action)="([^"]*)"', one, tok)


def blog_map(code):
    """Blog de la langue (s'il existe) : index et articles traduits."""
    reg_p = ROOT / code / "blog" / "articles.json"
    if not (ROOT / code / "blog" / "index.html").exists() or not reg_p.exists():
        return {}
    fr_reg = json.loads((ROOT / "blog" / "articles.json").read_text(encoding="utf-8"))
    out = {"/blog/": f"/{code}/blog/"}
    for k, e in json.loads(reg_p.read_text(encoding="utf-8")).items():
        if k in fr_reg:
            out[f"/blog/{fr_reg[k]['slug']}/"] = f"/{code}/blog/{e['slug']}/"
    return out


CJK = ("ja", "zh")
CJK_CHAR = re.compile(r"[\u3000-\u30ff\u3400-\u9fff\uff00-\uffef]")


def build(fr_path, code):
    L = langs.LANGS[code]
    pmap = {**langs.path_map(code), **blog_map(code)}
    out_path = pmap[fr_path]
    table = {r["fr"]: r.get(code) for r in load(code, fr_path)}
    page = source_page(fr_path, code)
    missing = [s for s in segments(page) if not table.get(s)]
    if missing:
        sys.exit(f"/{code}{fr_path} : {len(missing)} texte(s) sans traduction dans tools/i18n/{code}/{name_of(fr_path)}.json "
                 f"(python3 tools/i18n_build.py --extract {code} puis remplir) :\n"
                 + "\n".join("  " + m[:90] for m in missing[:15]))

    def tr_json(obj):
        if isinstance(obj, dict):
            return {k: (tr_json(v) if k not in ("@context", "@type", "@id") else v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [tr_json(v) for v in obj]
        if isinstance(obj, str):
            return table.get(obj, obj)
        return obj

    out = []
    for tok in TOKEN.split(page):
        if not tok:
            continue
        if tok.startswith("<script") and "application/ld+json" in tok[:80]:
            head = re.match(r"<script[^>]*>", tok).group(0)
            body = tok[len(head):-len("</script>")]
            out.append(head + json.dumps(tr_json(json.loads(body)), ensure_ascii=False).replace("</", "<\\/") + "</script>")
        elif tok.startswith("<!--") or tok.startswith("<script") or tok.startswith("<style"):
            out.append(tok)
        elif tok.startswith("<"):
            tok = ATTRS.sub(lambda m: f'{m.group(1)}="{table.get(m.group(2), m.group(2))}"', tok)
            tok = META.sub(lambda m: m.group(1) + table.get(m.group(2), m.group(2)) + m.group(3), tok)
            if re.match(r"<(a|link|img|source|script|iframe|form)\b", tok) and not tok.startswith('<link rel="alternate"'):
                tok = rewrite_links(tok, fr_path, pmap)
            out.append(tok)
        elif tok.strip() and LETTER.search(tok):
            s, t = tok.strip(), table[tok.strip()]
            lead, trail = tok[:len(tok) - len(tok.lstrip())], tok[len(tok.rstrip()):]
            if code in CJK:  # pas d'espace entre une balise et un texte japonais ou chinois
                lead = "" if CJK_CHAR.match(t[:1]) else lead
                trail = "" if CJK_CHAR.match(t[-1:]) else trail
            out.append(lead + t + trail)
        elif code in CJK and tok.strip() in (".", ")."):  # ponctuation pleine chasse apres un lien
            out.append(tok.replace(").", "）。").replace(".", "。"))
        else:
            out.append(tok)
    page = "".join(out)

    alts = langs.alternates(fr_path, live=sorted(set(langs.LIVE) | {code}))
    page = page.replace('<html lang="fr">', f'<html lang="{L["html"]}">', 1)
    page = page.replace('<meta property="og:locale" content="fr_FR">',
                        f'<meta property="og:locale" content="{L["og"]}">\n<meta property="og:locale:alternate" content="fr_FR">', 1)
    page = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{SITE}{out_path}">', page)
    page = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{SITE}{out_path}">', page)
    page = langs.set_hreflang(page, alts)
    if "<!--lang-sw-->" not in page:
        sys.exit(f"{fr_path} : selecteur de langue introuvable")
    page = page.replace("<!--lang-sw-->", lang_li(code, alts))
    js = f'<script src="/assets/i18n/{code}.js?v={JS_VERSION}"></script>'
    page = page.replace("</head>", js + "\n</head>", 1)
    if fr_path == "/":
        page = page.replace("</head>", faq_jsonld(page) + "\n</head>", 1)
    return out_path, page


def extract(code):
    (I18N / code).mkdir(parents=True, exist_ok=True)
    for fr_path in langs.PAGES:
        if code not in langs.PAGES[fr_path]:
            continue
        rows = load(code, fr_path)
        known = {r["fr"] for r in rows}
        ref = en_ref(fr_path)
        new = [s for s in segments(source_page(fr_path, code)) if s not in known]
        for s in new:
            en = ref.get(s, "")
            # noms propres, chiffres, codes : identiques en anglais, donc dans toute langue
            rows.append({"fr": s, "en": en, code: s if en and en == s else ""})
        p = I18N / code / f"{name_of(fr_path)}.json"
        p.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{p.relative_to(ROOT)} : {len(new)} ajout(s), {sum(1 for r in rows if not r.get(code))} a traduire")


BLOG_EXTRA_KEYS = ["youtube", "diag_box", "index_alt", "index_h1", "index_sub", "written_by", "index_title",
                   "index_desc", "months", "date", "published", "updated", "job"]


def make_blog(code):
    """tools/i18n/<code>/blog.json (habillage du blog, lu par en_blog.py) a partir des menus
    deja traduits des pages et de tools/i18n/<code>/blog-extra.json (textes propres au blog)."""
    from en_blog import CHROME, INDEX_CHROME
    t = {}
    for f in sorted((I18N / code).glob("*.json")):
        rows = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(rows, list):
            for r in rows:
                if r.get(code):
                    t.setdefault(r["fr"], r[code])
    x = json.loads((I18N / code / "blog-extra.json").read_text(encoding="utf-8"))
    miss = [k for k in BLOG_EXTRA_KEYS if not x.get(k)]
    if miss:
        sys.exit(f"blog-extra.json ({code}) : a remplir : {miss}")

    def tr(fr):
        if fr not in t:
            sys.exit(f"blog {code} : texte du menu sans traduction : {fr}")
        return t[fr]
    def tag(fr_html):
        m = re.fullmatch(r"(.*?>)([^<>]+)(</a>|</h3>)", fr_html)
        return m.group(1) + tr(m.group(2)) + m.group(3)
    rows = []
    for row in CHROME:
        fr = row[0]
        n = row[2] if len(row) > 2 else 1
        if fr.startswith("aria-label="):
            new = f'aria-label="{tr("Ouvrir le menu")}"'
        elif "YouTube" in fr:
            new = f'>{x["youtube"]}</a>'
        elif fr.startswith("Le diagnostic offert en 9 questions"):
            new = x["diag_box"]
        elif fr.startswith("Ma mission") or fr.startswith("Quelle fuite"):
            new = tr(fr)
        else:
            new = tag(fr)
        rows.append([fr, new, n])
    idx = [[INDEX_CHROME[0][0], f'alt="{x["index_alt"]}"', 1],
           [INDEX_CHROME[1][0], f'<h1>{x["index_h1"]}</h1>', 1],
           [INDEX_CHROME[2][0], x["index_sub"], 1],
           [INDEX_CHROME[3][0], x["written_by"], None]]
    out = {"_doc": "Genere par python3 tools/i18n_build.py --blog " + code + " (ne pas modifier a la main : "
           "corriger blog-extra.json ou les pages, puis relancer).",
           "chrome": rows, "index_chrome": idx, "home": tr("Accueil"), "blog": tr("Articles"),
           **{k: x[k] for k in ("index_title", "index_desc", "months", "date", "published", "updated", "job")}}
    (I18N / code / "blog.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"tools/i18n/{code}/blog.json ecrit")


def fr_home():
    """Hreflang et selecteur de l'accueil francais (les autres pages FR : en_pages.py)."""
    f = page_file("/")
    alts = langs.alternates("/")
    return f, langs.set_switch(langs.set_hreflang(f.read_text(encoding="utf-8"), alts), "fr", alts)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--blog" in sys.argv:
        for code in args:
            make_blog(code)
        return 0
    if "--extract" in sys.argv:
        for code in args:
            extract(code)
        return 0
    check = "--check" in sys.argv
    codes = args or [c for c in langs.LIVE if c not in ("fr", "en")]
    stale = []
    jobs = [fr_home()]
    for code in codes:
        for fr_path in langs.PAGES:
            if code in langs.PAGES[fr_path]:
                out_path, page = build(fr_path, code)
                jobs.append((page_file(out_path), page))
    for f, content in jobs:
        if not f.exists() or f.read_text(encoding="utf-8") != content:
            stale.append(str(f.relative_to(ROOT)))
            if not check:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(content, encoding="utf-8")
    if check:
        print("pas a jour : " + ", ".join(stale) if stale else "pages a jour.")
        return 1 if stale else 0
    print("ecrit : " + (", ".join(stale) if stale else "rien (deja a jour)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
