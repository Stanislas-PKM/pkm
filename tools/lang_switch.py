"""Selecteur de langue du menu : menu deroulant natif (<details>), la langue courante
en titre (drapeau + code), la liste des langues ecrites dans leur propre langue.
Les liens restent dans le HTML (lus par Google). Langues : tools/langs.py."""
import re
from langs import LANGS, LIVE

# anciens formats (lien seul « English »/« Français », pastille FR | EN) et format actuel
LI_RE = re.compile(r'<li(?: data-lang)?><a [^>]*hreflang="(?:fr|en)" lang="(?:fr|en)">(?:English|Français)</a></li>'
                   r'|<li class="lang-sw"[^>]*>.*?</details></li>'
                   r'|<li class="lang-sw"[^>]*>(?:(?!<details).)*?</li>', re.S)

LABEL = {"fr": "Langue", "en": "Language", "es": "Idioma", "pt": "Idioma", "de": "Sprache", "it": "Lingua",
         "ru": "Язык", "pl": "Język", "ja": "言語", "zh": "语言"}


def li(cur, alts):
    """cur : langue de la page ; alts : {langue: chemin} des versions publiees."""
    L = LANGS[cur]
    items = []
    for code in LIVE:
        if code not in alts:
            continue
        c = LANGS[code]
        if code == cur:
            items.append(f'<span lang="{c["html"]}" data-flag="{c["flag"]}" aria-current="true">{c["name"]}</span>')
        else:
            items.append(f'<a href="{alts[code]}" hreflang="{c["hreflang"]}" lang="{c["html"]}" data-flag="{c["flag"]}">{c["name"]}</a>')
    label = LABEL.get(cur, "Language")
    return (f'<li class="lang-sw" data-lang><details><summary aria-label="{label} : {L["name"]}">'
            f'<span data-flag="{L["flag"]}">{L["short"]}</span></summary>'
            f'<span class="lang-list">{"".join(items)}</span></details></li>')
