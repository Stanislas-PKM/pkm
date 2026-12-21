"""FAQ balisee (JSON-LD FAQPage) sur les articles de blog de toutes les langues.

Chaque article a une section <section class="article-faq"> faite de paires
<h3>question</h3><p>reponse</p> : on en tire un bloc FAQPage, place juste
avant </head> entre les marqueurs <!-- seo:faq --> (idempotent, aucun texte
visible modifie). Appele a la fin de sorank_publish.py ; a la main :
python3 tools/faq_ld.py
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEC = re.compile(r'<section class="article-faq">(.*?)</section>', re.S)
QA = re.compile(r"<h3[^>]*>(.*?)</h3>\s*<p[^>]*>(.*?)</p>", re.S)
OLD = re.compile(r"\n?<!-- seo:faq -->.*?<!-- /seo:faq -->", re.S)


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def apply(page):
    page = OLD.sub("", page)
    m = SEC.search(page)
    if not m:
        return page
    qa = [(text(q), text(a)) for q, a in QA.findall(m.group(1))]
    qa = [(q, a) for q, a in qa if q and a]
    if not qa:
        return page
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}
    block = ('<!-- seo:faq --><script type="application/ld+json">'
             + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script><!-- /seo:faq -->")
    return page.replace("</head>", block + "\n</head>", 1)


def run():
    n = 0
    for f in list(ROOT.glob("blog/*/index.html")) + list(ROOT.glob("*/blog/*/index.html")):
        old = f.read_text(encoding="utf-8")
        new = apply(old)
        if new != old:
            f.write_text(new, encoding="utf-8")
            n += 1
    return n


if __name__ == "__main__":
    print(f"FAQ balisee : {run()} article(s) mis a jour")
