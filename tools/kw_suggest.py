"""Recherche de mots-cles par langue : suggestions Google (autocompletion) des pays vises.

python3 tools/kw_suggest.py <code> "graine 1" ["graine 2" ...] [--deep]

Pour chaque graine (le sujet dans la langue cible, ex. es "gto poker", ja "ポーカー gto"),
affiche ce que les joueurs tapent vraiment, avec le nombre de pays ou la suggestion
apparait (indice de volume). --deep ajoute les variantes « graine a » ... « graine z »
(langues a alphabet latin ou cyrillique). Gratuit, sans compte. A utiliser avant de
choisir title, H1, meta description et slug d'une page ou d'un article traduit.
"""
import json
import string
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter

MARKETS = {  # code -> (hl, [gl...])
    "fr": ("fr", ["fr", "be", "ch"]), "en": ("en", ["us", "gb", "ca"]),
    "es": ("es", ["es", "mx", "ar", "co"]), "pt": ("pt-BR", ["br"]),
    "de": ("de", ["de", "at", "ch"]), "it": ("it", ["it"]), "ru": ("ru", ["ru", "kz", "by"]),
    "pl": ("pl", ["pl"]), "ja": ("ja", ["jp"]), "zh": ("zh-CN", ["sg", "my", "tw"]),
}
CYR = "абвгдежзиклмнопрстуфхцчшэюя"


def suggest(q, hl, gl):
    url = ("https://suggestqueries.google.com/complete/search?client=firefox&"
           + urllib.parse.urlencode({"hl": hl, "gl": gl, "q": q}))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8", "replace"))[1]
    except Exception:
        return []


def main():
    args = [a for a in sys.argv[1:] if a != "--deep"]
    deep = "--deep" in sys.argv
    if len(args) < 2 or args[0] not in MARKETS:
        sys.exit(__doc__)
    code, seeds = args[0], args[1:]
    hl, gls = MARKETS[code]
    letters = CYR if code == "ru" else ("" if code in ("ja", "zh") else string.ascii_lowercase)
    for seed in seeds:
        qs = [seed] + ([f"{seed} {c}" for c in letters] if deep else [])
        cnt = Counter()
        for gl in gls:
            seen = set()
            for q in qs:
                seen.update(s.strip().lower() for s in suggest(q, hl, gl))
                time.sleep(0.15)
            cnt.update(seen)
        print(f"## {seed} ({code} : {', '.join(gls)})")
        for s, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))[:40]:
            print(f"  {n}  {s}")


if __name__ == "__main__":
    main()
