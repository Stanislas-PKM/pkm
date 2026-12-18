#!/usr/bin/env python3
"""Enrichit les articles du blog (idempotent, appelé par sorank_publish.py) :
- en-tête : og, twitter, JSON-LD BlogPosting + fil d'Ariane ;
- fin d'article : encart vers La Salle du Temps (articles coaching/mentorat)
  et bloc « Lire aussi » de 3 articles proches (maillage interne).
Les blocs sont entre marqueurs <!-- seo:... --> et remplacés à chaque passage."""
import hashlib, html, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOG = ROOT / "blog"
SITE = "https://vincentcoachpoker.com"
OG_DEFAULT = f"{SITE}/assets/img/og/og-vincent-coach-poker.jpg"
AUTHOR = {"@type": "Person", "@id": f"{SITE}/#vincent", "name": "Vincent Bellepaume",
          "alternateName": "Vincent Coach Poker", "url": f"{SITE}/mon-parcours/",
          "jobTitle": "Coach poker", "sameAs": ["https://www.youtube.com/@vincentcoachpoker"]}
COACHING = re.compile(r"coach|mentorat|accompagnement|formation", re.I)
STOP = set("avec pour dans quel quelle quels quelles comment entre votre vous vos plus sans cette faut sont être avoir mieux vraiment choisir poker quand après avant faire peut est-ce what".split())
ENCARTS = [
    'Pour travailler ces points avec un cadre et un suivi, découvrez <a href="/la-salle-du-temps/">notre coaching poker, La Salle du Temps</a>, animé par <a href="/">Vincent Coach Poker</a>.',
    'Vous voulez un plan de travail et des mains corrigées chaque semaine ? <a href="/la-salle-du-temps/">Le coaching de poker La Salle du Temps</a> a été pensé pour ça par <a href="/">Vincent Coach Poker</a>.',
    'Pour progresser avec un suivi personnel plutôt que seul, découvrez <a href="/la-salle-du-temps/">le mentorat poker de La Salle du Temps</a>, créé par <a href="/">Vincent Coach Poker</a>.',
]


def esc(s):
    return html.escape(s or "", quote=True)


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).replace("\xa0", " ").strip()


def tokens(t):
    return {w for w in re.findall(r"[a-zàâçéèêëîïôûùüÿœ0-9]{4,}", t.lower()) if w not in STOP}


def strip_blocks(s):
    return re.sub(r"\n?<!-- seo:(head|fin) -->.*?<!-- /seo:\1 -->", "", s, flags=re.S)


def iso(d):
    d = str(d or "")
    return d[:19] + "Z" if len(d) >= 19 else d


def run(reg=None):
    if reg is None:
        reg = json.loads((BLOG / "articles.json").read_text(encoding="utf-8"))
    arts = [e for e in reg.values() if (BLOG / e["slug"] / "index.html").exists() and not e.get("redirect_to")]
    toks = {e["slug"]: tokens(e["title"]) for e in arts}
    coach = {e["slug"]: bool(COACHING.search(e["title"])) for e in arts}
    # liens entrants actuels (hors blocs SEO), pour favoriser les articles peu liés
    inbound = {e["slug"]: 0 for e in arts}
    bodies = {}
    for e in arts:
        s = strip_blocks((BLOG / e["slug"] / "index.html").read_text(encoding="utf-8"))
        bodies[e["slug"]] = s
        for m in set(re.findall(r'href="(?:https://vincentcoachpoker\.com)?/blog/([^/"#]+)/', s)):
            if m in inbound and m != e["slug"]:
                inbound[m] += 1
    used = {e["slug"]: 0 for e in arts}
    for e in sorted(arts, key=lambda x: x["slug"]):
        slug = e["slug"]
        cands = []
        for o in arts:
            if o["slug"] == slug:
                continue
            score = len(toks[slug] & toks[o["slug"]]) * 3 + (2 if coach[slug] == coach[o["slug"]] else 0)
            cands.append((-score, inbound[o["slug"]] + used[o["slug"]], hashlib.md5((slug + o["slug"]).encode()).hexdigest(), o))
        cands.sort(key=lambda c: c[:3])
        rel = [c[3] for c in cands[:3]]
        for o in rel:
            used[o["slug"]] += 1
        s = bodies[slug]
        url = f"{SITE}/blog/{slug}/"
        desc = e.get("meta_description") or ""
        img = (e.get("featured_image") or {}).get("url") or OG_DEFAULT
        data = {"@context": "https://schema.org", "@graph": [
            {"@type": "BlogPosting", "headline": clean(e["title"])[:110], "description": desc,
             "url": url, "mainEntityOfPage": url, "image": img, "inLanguage": "fr-FR",
             "datePublished": iso(e.get("published_at")), "dateModified": iso(e.get("updated_at") or e.get("published_at")),
             "author": AUTHOR, "publisher": {"@id": f"{SITE}/#vincent"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
                {"@type": "ListItem", "position": 3, "name": clean(e["title"]), "item": url}]}]}
        head = "\n".join([
            "<!-- seo:head -->",
            '<meta property="og:site_name" content="Vincent Coach Poker">',
            '<meta property="og:locale" content="fr_FR">',
            '<meta property="og:type" content="article">',
            f'<meta property="og:url" content="{url}">',
            f'<meta property="og:title" content="{esc(clean(e["title"]))}">',
            f'<meta property="og:description" content="{esc(desc)}">',
            f'<meta property="og:image" content="{esc(img)}">',
            '<meta name="twitter:card" content="summary_large_image">',
            '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>",
            "<!-- /seo:head -->"])
        fin = ["<!-- seo:fin -->"]
        if coach[slug]:
            v = ENCARTS[int(hashlib.md5(slug.encode()).hexdigest(), 16) % len(ENCARTS)]
            fin.append(f'<aside class="seo-encart"><p>{v}</p></aside>')
        fin.append('<nav class="seo-lire" aria-label="Lire aussi"><h2>Lire aussi</h2><ul>' + "".join(
            f'<li><a href="/blog/{o["slug"]}/">{esc(clean(o["title"]))}</a></li>' for o in rel) + "</ul></nav>")
        fin.append("<!-- /seo:fin -->")
        s = s.replace("</head>", head + "\n</head>", 1)
        if "</article>" in s:
            s = s.replace("  </article>", "\n".join(fin) + "\n  </article>", 1) if "  </article>" in s else s.replace("</article>", "\n".join(fin) + "\n</article>", 1)
        path = BLOG / slug / "index.html"
        if path.read_text(encoding="utf-8") != s:
            path.write_text(s, encoding="utf-8")
    orph = sum(1 for k in inbound if inbound[k] + used[k] == 0)
    print(f"seo_enrich : {len(arts)} articles, {sum(coach.values())} avec encart, {orph} sans lien entrant")


if __name__ == "__main__":
    run()
