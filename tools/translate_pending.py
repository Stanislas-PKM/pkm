#!/usr/bin/env python3
"""Articles francais a traduire pour un blog traduit (utilise par les crons
Harness « Blog anglais » et « Blog espagnol et portugais » du topic site-web).
Option --lang CODE (en par defaut ; es, pt, ou toute langue de tools/langs.py).

  python3 tools/translate_pending.py --list         etat : traduits, a mettre a jour, ecartes
  python3 tools/translate_pending.py --next 2       les 2 prochains articles a traduire (JSON)
  python3 tools/translate_pending.py --export ID    l'article francais a traduire (JSON)

Ordre de --next : d'abord les traductions perimees (l'article francais a ete
mis a jour par SoRank), puis les nouveaux articles (publies depuis NEW_SINCE,
le lancement du blog anglais), puis la liste prioritaire, puis le reste du plus recent au plus
ancien. Sont ecartes : les articles coaching / mentorat (ils se cannibalisent
en francais, on ne recopie pas le probleme) et ceux propres au marche francais.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FR_REG = ROOT / "blog" / "articles.json"
LANG = "en"
if "--lang" in sys.argv:
    i = sys.argv.index("--lang")
    LANG = sys.argv[i + 1]
    del sys.argv[i:i + 2]
EN_REG = ROOT / "en" / "blog" / "articles.json"
TR_REG = ROOT / LANG / "blog" / "articles.json"

COACHING = re.compile(r"coach|mentorat|mentor|accompagnement|formation", re.I)
FRENCH_MARKET = re.compile(
    r"poker-academie|pokerpro|winamax|pmu|unibet|betclic|partouche|barriere|"
    r"france|francais|fiscal|impot|anj\b|arjel|legal|vincent-coach-poker-ou", re.I)
# Les articles publies par SoRank a partir de cette date sont traduits en
# premier (double publication) ; les plus anciens suivent la reprise par lots.
NEW_SINCE = {"en": "2026-12-19"}.get(LANG, "2026-12-21")
PRIORITY = ["gto-poker", "comment-gerer-la-variance", "le-tilt-comment-garder-son-sang-froid",
            "strategie-de-tournoi", "comment-bluffer-au-poker", "overbet", "gutshot",
            "open-shove-poker", "quelle-bankroll-pour-chaque-format", "quand-relancer-au-poker"]
# Articles qui remontent dans Google (releve hebdomadaire Search Console) : passent
# en tete de la liste prioritaire. tools/i18n/priority.json = {"all": [slugs FR],
# "<code>": [slugs FR propres a une langue]}.
_PJ = ROOT / "tools" / "i18n" / "priority.json"
if _PJ.exists():
    _p = json.loads(_PJ.read_text(encoding="utf-8"))
    _extra = _p.get(LANG, []) + _p.get("all", [])
    PRIORITY = list(dict.fromkeys(_extra + PRIORITY))


def load(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


# Articles hors sujet ou sans interet pour le blog anglais (decision du 19/12).
SKIP = {"play-deep-tables-or-not": "hors sujet (jeu de role)",
        "offre-decouverte-poker-mtt-gratuite": "offre francaise avec audit",
        # doublons d'un sujet deja traduit : en anglais ils se feraient concurrence
        "quand-folder-et-pourquoi": "doublon de when-to-fold-in-poker",
        "slowplay-nash-poker": "doublon de slow-play-poker",
        "joueur-poker-pro": "doublon de professional-poker-player",
        "comment-devenir-joueur-pro": "doublon de professional-poker-player",
        "devenir-rentable-au-poker": "doublon de winning-poker-player",
        "gerer-les-swings-au-poker": "doublon de poker-downswing",
        "comment-prendre-des-decisions-grace-aux-probabilites-au-poker": "doublon de poker-odds-calculation"}


def excluded(e):
    if e["slug"] in SKIP:
        return SKIP[e["slug"]]
    text = e["slug"] + " " + e.get("title", "")
    if COACHING.search(text):
        return "coaching/mentorat"
    if FRENCH_MARKET.search(text):
        return "marche francais"
    if e.get("redirect_to"):
        return "redirige"
    return None


def queue():
    fr, en = load(FR_REG), load(TR_REG)
    recent = NEW_SINCE
    stale, new, prio, rest, skipped = [], [], [], [], []
    for k, e in fr.items():
        why = excluded(e)
        if why:
            skipped.append((k, e, why))
            continue
        t = en.get(k)
        if t:
            if e.get("revision") and t.get("source_revision") != e.get("revision"):
                stale.append((k, e))
            continue
        if str(e.get("published_at", "")) >= recent:
            new.append((k, e))
        elif e["slug"] in PRIORITY:
            prio.append((k, e))
        else:
            rest.append((k, e))
    prio.sort(key=lambda x: PRIORITY.index(x[1]["slug"]))
    rest.sort(key=lambda x: str(x[1].get("published_at", "")), reverse=True)
    new.sort(key=lambda x: str(x[1].get("published_at", "")))
    return stale, new, prio, rest, skipped, en


def article_html(slug):
    s = (ROOT / "blog" / slug / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<article class="section wrap prose">\n?(.*?)\n?\s*</article>', s, re.S)
    body = m.group(1) if m else ""
    return re.sub(r"\n?<!-- seo:(\w+) -->.*?<!-- /seo:\1 -->", "", body, flags=re.S).strip()


def en_html(article_id):
    e = load(EN_REG).get(article_id)
    if not e:
        return None
    p = ROOT / "en" / "blog" / e["slug"] / "content.html"
    return p.read_text(encoding="utf-8") if p.exists() else None


def main():
    args = sys.argv[1:]
    stale, new, prio, rest, skipped, en = queue()
    if not args or args[0] == "--list":
        print(f"traduits : {len(en)} ; a mettre a jour : {len(stale)} ; nouveaux : {len(new)} ; "
              f"prioritaires : {len(prio)} ; reste : {len(rest)} ; ecartes : {len(skipped)}")
        for label, rows in (("a mettre a jour", stale), ("nouveaux", new), ("prioritaires", prio)):
            for k, e in rows:
                print(f"  {label} : {e['slug']} ({k})")
        return 0
    if args[0] == "--next":
        n = int(args[1]) if len(args) > 1 else 2
        rows = (stale + new + prio + rest)[:n]
        print(json.dumps([{"id": k, "slug": e["slug"], "title": e["title"], "revision": e.get("revision", ""),
                           "update": k in en} for k, e in rows], ensure_ascii=False, indent=1))
        return 0
    if args[0] == "--export" and len(args) > 1:
        fr = load(FR_REG)
        e = fr[args[1]]
        print(json.dumps({"translation_of": args[1], "source_revision": e.get("revision", ""),
                          "lang": LANG, "slug_fr": e["slug"], "existing_slug": (en.get(args[1]) or {}).get("slug"),
                          "existing_en_slug": (load(EN_REG).get(args[1]) or {}).get("slug"),
                          "title": e["title"], "meta_description": e.get("meta_description", ""),
                          "image_alt": (e.get("featured_image") or {}).get("alt", ""),
                          "content": article_html(e["slug"]),
                          # hors anglais : la version anglaise (deja adaptee, sans appel) sert de reference
                          "en_reference": en_html(args[1]) if LANG != "en" else None}, ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
