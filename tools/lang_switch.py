"""Selecteur de langue du menu (21/12) : « FR | EN », la langue courante surlignee
et non cliquable, l'autre en lien avec hreflang. Partage par en_home, en_pages, en_blog."""
import re

LABEL = {"fr": "FR", "en": "EN"}
TITLE = {"fr": "Version française", "en": "English version"}

# ancien format (lien seul « English »/« Français ») et nouveau format
LI_RE = re.compile(r'<li(?: data-lang)?><a [^>]*hreflang="(?:fr|en)" lang="(?:fr|en)">(?:English|Français)</a></li>'
                   r'|<li class="lang-sw"[^>]*>.*?</li>', re.S)


def li(cur, other_href):
    other = "en" if cur == "fr" else "fr"
    cur_html = f'<span lang="{cur}" aria-current="true">{LABEL[cur]}</span>'
    oth_html = (f'<a href="{other_href}" hreflang="{other}" lang="{other}" '
                f'title="{TITLE[other]}" aria-label="{TITLE[other]}">{LABEL[other]}</a>')
    parts = [cur_html, oth_html] if cur == "fr" else [oth_html, cur_html]
    return f'<li class="lang-sw" data-lang>{"".join(parts)}</li>'
