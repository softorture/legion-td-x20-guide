#!/usr/bin/env python3
"""Render the markdown guides into site pages (docs/<page>/index.html) and keep one navigation row on every page.
python tools/build_pages.py   (run from the repo root, needs: pip install markdown)"""
import re, shutil, html
from pathlib import Path
import markdown, markdown.extensions.toc

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
PAGES = [  # key, title in the nav, folder under docs ('' = site root), markdown source or None
    ("cheat", "Шпаргалка", "cheatsheet", "README.md"),
    ("guide", "Гайд", "guide", "reference.md"),
    ("builds", "Билды по волнам", "builds", None),
    ("stats", "Статистика юнитов", "", None),
    ("tournament", "Турнирные факты", "tournament", "tournament.md"),
    ("research", "Подробный разбор", "research", "research.md"),
]
LINKS = {"README.md": "cheatsheet/", "reference.md": "guide/", "research.md": "research/", "tournament.md": "tournament/",
         "https://softorture.github.io/legion-td-x20-guide/builds/": "builds/",
         "https://softorture.github.io/legion-td-x20-guide/": "", "assets/": "assets/"}
NAV_CSS = """.sitenav{display:flex;flex-wrap:wrap;gap:8px}
.sitenav a{display:inline-flex;align-items:center;min-height:40px;padding:8px 14px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);text-decoration:none;font-weight:500}
.sitenav a:hover{border-color:var(--accent)}
.sitenav a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.sitenav a[aria-current="page"]{background:var(--accent);border-color:var(--accent);color:#fff}
"""


def nav(cur, depth):
    up = "../" * depth
    out = '<nav class="sitenav" aria-label="Разделы гайда">'
    for key, title, folder, _ in PAGES:
        href = up + (folder + "/" if folder else "") or "./"
        out += f'<a href="{href}"' + (' aria-current="page"' if key == cur else "") + f">{title}</a>"
    return out + "</nav>"


PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500;600&family=Unbounded:wght@500;600&display=swap" rel="stylesheet">
<style>
/* layout: reading page. navigation row, then the guide text in one column of comfortable width */
:root{{--bg:#f4f3ef;--surface:#fff;--ink:#1b1d1f;--ink-2:#5f6468;--line:#dedcd5;--accent:#257de0;--accent-soft:#dbe9fa;
  --font-display:"Unbounded","Golos Text",system-ui,sans-serif;--font-body:"Golos Text",system-ui,-apple-system,"Segoe UI",sans-serif}}
@media (prefers-color-scheme: dark){{:root{{color-scheme:dark;--bg:#15171a;--surface:#1e2125;--ink:#eceae4;--ink-2:#a0a4a8;--line:#33373c;--accent:#338ced;--accent-soft:#1d3552}}}}
*{{box-sizing:border-box}}
html,body{{margin:0}}
body{{background:var(--bg);color:var(--ink);font-family:var(--font-body);font-size:16px;line-height:1.6}}
main{{max-width:860px;margin:0 auto;padding:28px 16px 64px;display:flex;flex-direction:column;gap:24px}}
article{{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:24px 28px}}
article h1{{font-family:var(--font-display);font-weight:600;font-size:26px;line-height:1.25;margin:0 0 12px;text-wrap:balance}}
article h2{{font-family:var(--font-display);font-weight:500;font-size:19px;line-height:1.3;margin:32px 0 10px;text-wrap:balance}}
article h3{{font-size:16px;font-weight:600;margin:22px 0 8px}}
article p,article li{{max-width:72ch}}
article p{{margin:0 0 12px}}
article ul,article ol{{margin:0 0 12px;padding-left:22px}}
article li{{margin:4px 0}}
article a{{color:var(--accent)}}
article strong{{font-weight:600}}
article code{{font-size:.92em;background:var(--accent-soft);padding:1px 5px;border-radius:4px}}
article img{{max-width:100%;height:auto;background:#fff;border-radius:8px;border:1px solid var(--line)}}
article blockquote{{margin:0 0 12px;padding:4px 14px;border-left:3px solid var(--accent);color:var(--ink-2)}}
.tbl{{overflow-x:auto;margin:0 0 14px;border:1px solid var(--line);border-radius:8px}}
table{{border-collapse:collapse;width:100%;font-size:14.5px;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-weight:600;background:var(--bg)}}
tr:last-child td{{border-bottom:0}}
.toc{{font-size:14px;color:var(--ink-2)}}
.toc a{{color:inherit}}
{nav_css}
@media (max-width:600px){{article{{padding:18px 16px}} article h1{{font-size:21px}}}}
</style>
</head>
<body>
<main>
{nav}
{toc}
<article>
{body}
</article>
</main>
</body>
</html>
"""


def render(src, depth):
    text = (ROOT / src).read_text(encoding="utf-8")
    text = re.sub(r"^\*\*\[Шпаргалка\].*\*\*\s*\n", "", text, flags=re.M)  # the markdown nav line is replaced by the page nav
    md = markdown.Markdown(extensions=["tables", "toc", "sane_lists"], extension_configs={"toc": {"slugify": markdown.extensions.toc.slugify_unicode}})
    body = md.convert(text)
    up = "../" * depth

    def fix(m):
        href = m.group(1)
        for k, v in LINKS.items():
            if href == k or (k.endswith("/") and href.startswith(k) and k == "assets/"):
                href = up + (v + href[len(k):] if k == "assets/" else v) or "./"
                break
            if href.startswith(k + "#"):
                href = up + v + href[len(k):]
                break
        return f'href="{href}"' if m.group(0).startswith("href") else f'src="{href}"'
    body = re.sub(r'(?:href|src)="([^"]+)"', lambda m: fix(m), body)
    body = re.sub(r"<table>", '<div class="tbl"><table>', body).replace("</table>", "</table></div>")
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)
    toc = ""
    if len(heads) >= 5:
        toc = '<p class="toc">' + " · ".join(f'<a href="#{i}">{re.sub("<[^>]+>", "", t)}</a>' for i, t in heads) + "</p>"
    title = re.sub("<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", body).group(1))
    return title, toc, body


def patch_nav(path, cur, depth):
    s = path.read_text(encoding="utf-8")
    if "sitenav{" not in s:
        s = s.replace("</style>", NAV_CSS + "</style>", 1)
    if '<nav class="sitenav"' in s:
        s = re.sub(r'<nav class="sitenav".*?</nav>', nav(cur, depth), s, count=1, flags=re.S)
    else:
        s = s.replace("<main>\n", "<main>\n" + nav(cur, depth) + "\n", 1)
    path.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    (DOCS / "assets").mkdir(exist_ok=True)
    for f in (ROOT / "assets").glob("*"):
        shutil.copy(f, DOCS / "assets" / f.name)
    for key, title, folder, src in PAGES:
        if not src:
            continue
        d = DOCS / folder; d.mkdir(exist_ok=True)
        t, toc, body = render(src, 1)
        (d / "index.html").write_text(PAGE.format(title=html.escape(t), nav_css=NAV_CSS, nav=nav(key, 1), toc=toc, body=body), encoding="utf-8")
        print("page", folder, len(body))
    patch_nav(DOCS / "index.html", "stats", 0)
    patch_nav(DOCS / "builds" / "index.html", "builds", 1)
    print("nav patched")
