#!/usr/bin/env python3
"""Render the markdown guides into site pages (docs/<page>/index.html) in the night map design and keep one navigation row on every page.
python tools/build_pages.py   (run from the repo root, needs: pip install markdown)

The cheatsheet page takes the interactive part (wave rail, wave card, starts, chart under sends) from docs/new/index.html
and puts README.md below it. Rebuild docs/new first when its data changes."""
import re, shutil, html, sys
from pathlib import Path
import markdown, markdown.extensions.toc

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
PAGES = [  # key, title in the nav, folder under docs ('' = site root), markdown source or None
    ("cheat", "Основы", "", "README.md"),
    ("guide", "Гайд", "guide", "reference.md"),
    ("captain", "Руль", "captain", "captain.md"),
    ("builds", "Билды", "builds", None),
    ("stats", "Статистика", "stats", None),
    ("tournament", "Турнирные факты", "tournament", "tournament.md"),
    ("rating", "Рейтинг ELO", "rating", None),
    ("research", "Разбор", "research", "research.md"),
]
LINKS = {"README.md": "", "reference.md": "guide/", "captain.md": "captain/", "research.md": "research/", "tournament.md": "tournament/",
         "https://softorture.github.io/legion-td-x20-guide/builds/": "builds/",
         "https://softorture.github.io/legion-td-x20-guide/stats/": "stats/", "https://softorture.github.io/legion-td-x20-guide/rating/": "rating/", "https://softorture.github.io/legion-td-x20-guide/cheatsheet/": "", "https://softorture.github.io/legion-td-x20-guide/": "", "assets/": "assets/"}
# kept for the stats page and the builds viewer, which carry their own light styles
NAV_CSS = """.sitenav{display:flex;flex-wrap:wrap;gap:8px}
.sitenav a{display:inline-flex;align-items:center;min-height:40px;padding:8px 14px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);text-decoration:none;font-weight:500}
.sitenav a:hover{border-color:var(--accent)}
.sitenav a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.sitenav a[aria-current="page"]{background:var(--accent);border-color:var(--accent);color:#fff}
"""

# chart colours, checked with the dataviz validator against the panel #1c2a44 (dark mode): gold and blue are the two series
# (high games, general stream), green the third stacked part; red is the leak colour
C_GOLD, C_BLUE, C_GREEN, C_RED = "#bb8a30", "#4f95dc", "#3fa86a", "#e0594d"

NAV_ICONS = {  # own line icons, 24x24, drawn with currentColor
    "cheat": '<path d="M12 6c-2-1.6-4.6-2-8-2v14c3.4 0 6 .4 8 2 2-1.6 4.6-2 8-2V4c-3.4 0-6 .4-8 2z"/><path d="M12 6v14"/>',
    "guide": '<path d="M7 4h11a2 2 0 0 1 2 2v1H9"/><path d="M7 4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V7"/><path d="M9 11h6M9 15h6"/>',
    "captain": '<circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="1.6"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.9l2.8 2.8M16.3 16.3l2.8 2.8M19.1 4.9l-2.8 2.8M7.7 16.3l-2.8 2.8"/>',
    "builds": '<path d="M3 20h18"/><path d="M5 20v-5h4v5M10 20V9h4v11M15 20v-8h4v8"/><path d="M10 9l2-3 2 3"/>',
    "stats": '<path d="M4 4v16h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    "tournament": '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 5H5v1a3 3 0 0 0 3 3M16 5h3v1a3 3 0 0 1-3 3M12 13v4M8.5 20h7M10 17h4v3h-4z"/>',
    "rating": '<path d="M3 20h18M4 20v-6h5v6M9.5 20V9h5v11M15 20v-4h5v4"/><path d="M12 3l.9 1.8 2 .3-1.5 1.400.4 2-1.8-1-1.8 1 .4-2L9.1 5.1l2-.3z"/>',
    "research": '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5M8 10.5h5M10.5 8v5"/>',
}
NAVX = """/*nav2*/
.sitenav{display:flex;flex-wrap:wrap;justify-content:center;gap:5px;padding:10px 10px 12px;position:relative;
  background:linear-gradient(0deg,rgba(79,181,117,.30),rgba(79,181,117,0) 7px),
    linear-gradient(180deg,rgba(215,171,85,.13),rgba(215,171,85,0) 45%),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='28'%3E%3Cg fill='none' stroke-width='1'%3E%3Cpath stroke='%23000' stroke-opacity='.32' d='M0 .5h56M0 14.5h56M14 0v14M42 0v14M0 14v14M28 14v14M56 14v14'/%3E%3Cpath stroke='%23fff' stroke-opacity='.045' d='M0 1.5h56M0 15.5h56M15 1v13M43 1v13M1 15v13M29 15v13'/%3E%3C/g%3E%3C/svg%3E"),
    linear-gradient(180deg,#26365a,#131b2e);
  box-shadow:inset 0 0 0 1px #8c7342,inset 0 0 0 2px rgba(0,0,0,.35),inset 0 -3px 0 0 #2c5f3a;
  clip-path:polygon(10px 0,calc(100% - 10px) 0,100% 10px,100% calc(100% - 10px),calc(100% - 10px) 100%,10px 100%,0 calc(100% - 10px),0 10px)}
.sitenav a{--cut:7px;display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:7px 11px 7px 9px;font-size:15px;background:rgba(17,25,43,.88);color:#ece4d2;
  text-decoration:none;font-weight:500;line-height:1.2;white-space:nowrap;border:0;border-radius:0;
  clip-path:polygon(var(--cut) 0,calc(100% - var(--cut)) 0,100% var(--cut),100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,var(--cut) 100%,0 calc(100% - var(--cut)),0 var(--cut));
  box-shadow:inset 0 0 0 1px #8c7342}
.sitenav a svg{width:18px;height:18px;flex:none;fill:none;stroke:#d7ab55;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.sitenav a:hover{background:rgba(35,54,90,.95);box-shadow:inset 0 0 0 1px #d7ab55;border-color:transparent}
.sitenav a[aria-current="page"]{background:linear-gradient(180deg,#e9c676,#c0923c);color:#1a1408;box-shadow:inset 0 0 0 1px #f4dfa6;font-weight:600}
.sitenav a[aria-current="page"] svg{stroke:#1a1408}
@media (max-width:820px){
  .sitenav{flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto;margin:0 -18px;padding:9px 18px 11px;scrollbar-width:none;clip-path:none;
    box-shadow:inset 0 1px 0 0 #8c7342,inset 0 -3px 0 0 #2c5f3a,inset 0 -4px 0 0 #8c7342}
  .sitenav::-webkit-scrollbar{display:none}
  .sitenav a{flex:none;font-size:16px}
}
/* one frame for every page: same width, same title, same lead */
main{max-width:1080px!important;padding:22px 18px 64px!important;gap:30px!important}
main h1{font-family:"Philosopher","Golos Text",serif!important;font-size:clamp(30px,4.6vw,48px)!important;line-height:1.1!important;letter-spacing:normal!important;max-width:760px!important;margin-top:0!important;text-wrap:balance}
main h1+p{font-size:17px!important;line-height:1.6!important;max-width:66ch!important}
@media (min-width:821px){.sitenav{flex-wrap:wrap!important;overflow:visible!important;margin:0!important}}
/* vertical rhythm: text never sits on a panel */
.prose h3{margin-bottom:12px!important}
.prose .medals{margin-bottom:22px!important}
.prose .pc,.prose .tbl{margin-bottom:20px!important}
.prose .shots{margin-top:8px!important;margin-bottom:20px!important}
.prose .facts,.prose .quotes,.prose .vids{margin-top:8px!important;margin-bottom:20px!important}
.prose details.raw{margin:-6px 0 20px!important}
.prose details.raw[open]>summary{margin-bottom:12px!important}
.prose details.why{margin-top:14px!important;margin-bottom:20px!important}
.prose details>:last-child{margin-bottom:0!important}
.prose ol.cl{margin-bottom:18px!important}
.crail-wrap+.ckey{margin-top:8px!important}
.ckey+.ccard{margin-top:16px!important}
main section{row-gap:16px}
main details[open]>summary.small{margin-bottom:12px}
.prose h2 img.hi{width:34px;height:34px;flex:0 0 auto;border-radius:4px;box-shadow:0 0 0 1px var(--gold-dim)}
/*end nav2*/
"""

NIGHT_CSS = """:root{
  --night:#152036; --panel:#1c2a44; --raised:#23365a; --line:#33476b;
  --gold:#d7ab55; --gold-dim:#8c7342; --text:#ece4d2; --text-2:#a7b1c3;
  --red:#e0594d; --green:#4fb575; --ice:#8fbbe3;
  --display:"Philosopher","Golos Text",serif; --body:"Golos Text",system-ui,-apple-system,"Segoe UI",sans-serif;
  --cut:10px;
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--night);color:var(--text);font-family:var(--body);font-size:16px;line-height:1.6;
  background-image:linear-gradient(rgba(143,187,227,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(143,187,227,.045) 1px,transparent 1px);
  background-size:32px 32px}
main{max-width:1080px;margin:0 auto;padding:22px 18px 64px;display:flex;flex-direction:column;gap:30px}
a{color:var(--gold)}
.chamfer{clip-path:polygon(var(--cut) 0,calc(100% - var(--cut)) 0,100% var(--cut),100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,var(--cut) 100%,0 calc(100% - var(--cut)),0 var(--cut))}
.sitenav{display:flex;flex-wrap:wrap;gap:6px}
.sitenav a{--cut:7px;display:inline-flex;align-items:center;min-height:40px;padding:8px 12px;background:var(--panel);color:var(--text);text-decoration:none;font-weight:500;
  clip-path:polygon(var(--cut) 0,calc(100% - var(--cut)) 0,100% var(--cut),100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,var(--cut) 100%,0 calc(100% - var(--cut)),0 var(--cut));
  box-shadow:inset 0 0 0 1px var(--gold-dim)}
.sitenav a:hover{box-shadow:inset 0 0 0 1px var(--gold)}
.sitenav a[aria-current="page"]{background:var(--gold);color:#1a1408;box-shadow:none}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:2px solid var(--ice);outline-offset:3px}
footer{color:var(--text-2);font-size:14px;display:flex;flex-direction:column;gap:6px}
footer p{margin:0}
@media (max-width:820px){
  .sitenav{flex-wrap:nowrap;overflow-x:auto;margin:0 -18px;padding:2px 18px 6px;scrollbar-width:none}
  .sitenav a{flex:none}
}
"""
NIGHT_CSS += NAVX
NAV_CSS += NAVX

# everything inside the markdown part lives under .prose, so the cheatsheet can carry it next to the concept styles
PROSE_CSS = """.prose{display:flex;flex-direction:column;gap:34px}
.prose .hero{display:flex;flex-direction:column;gap:10px}
.prose h1{font-family:var(--display);font-weight:700;font-size:clamp(30px,5vw,48px);line-height:1.1;margin:0;max-width:30ch;text-wrap:balance}
.prose .hero p{color:var(--text-2);font-size:17px;max-width:66ch;margin:0}
.prose .toc{display:flex;flex-wrap:wrap;gap:8px}
.prose .toc a{--cut:7px;display:inline-flex;align-items:center;gap:9px;font-size:14.5px;font-weight:600;line-height:1.2;padding:6px 14px 6px 7px;background:linear-gradient(180deg,var(--raised),var(--panel));color:var(--text);text-decoration:none;box-shadow:inset 0 0 0 1px var(--line);
  clip-path:polygon(var(--cut) 0,calc(100% - var(--cut)) 0,100% var(--cut),100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,var(--cut) 100%,0 calc(100% - var(--cut)),0 var(--cut))}
.prose .toc a.noi{padding-left:14px}
.prose .toc .ti{width:26px;height:26px;flex:none;border-radius:2px;display:grid;place-items:center;background:var(--night);box-shadow:0 0 0 1px var(--gold-dim)}
.prose .toc .ti img{width:26px;height:26px;border-radius:2px;display:block}
.prose .toc .ti svg{width:17px;height:17px;display:block}
.prose .toc a:hover,.prose .toc a:focus-visible{outline:none;color:#fff;box-shadow:inset 0 0 0 1px var(--gold);background:linear-gradient(180deg,#2a4068,var(--raised))}
.prose .toc a:hover .ti,.prose .toc a:focus-visible .ti{box-shadow:0 0 0 1px var(--gold)}
@media (max-width:600px){
  .prose .toc{display:grid;grid-template-columns:1fr 1fr;gap:6px}
  .prose .toc a{font-size:13.5px;padding:6px 8px 6px 6px;gap:8px}
  .prose .toc a.noi{padding-left:10px}
}
/* tournament cards */
.prose .quotes{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px;margin:4px 0 16px}
.prose .qc{--cut:9px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);padding:14px 18px 16px;margin:0;display:flex;flex-direction:column;gap:12px}
.prose .qc .qm{font-family:var(--display);font-size:46px;line-height:.5;height:16px;color:var(--gold);opacity:.6}
.prose .qc p{margin:0;font-size:16px;max-width:none;flex:1}
.prose .qc strong,.prose .facts strong{color:var(--gold);font-weight:700}
.prose .tbtn{--cut:6px;align-self:flex-start;display:inline-flex;align-items:center;gap:8px;padding:5px 12px 5px 9px;background:var(--raised);color:var(--text);text-decoration:none;font-weight:600;font-size:14px;font-variant-numeric:tabular-nums;box-shadow:inset 0 0 0 1px var(--gold-dim);
  clip-path:polygon(var(--cut) 0,calc(100% - var(--cut)) 0,100% var(--cut),100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,var(--cut) 100%,0 calc(100% - var(--cut)),0 var(--cut))}
.prose .tbtn svg{width:14px;height:14px;flex:none}
.prose .tbtn:hover,.prose .tbtn:focus-visible{outline:none;color:var(--gold);box-shadow:inset 0 0 0 1px var(--gold)}
.prose .facts{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px;margin:4px 0 16px;padding:0;list-style:none}
.prose .facts li{margin:0;padding:13px 15px;background:var(--panel);box-shadow:inset 3px 0 0 var(--gold),inset 0 0 0 1px var(--line);max-width:none}
.prose .vids{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px;margin:4px 0 16px}
.prose .vid{--cut:9px;display:grid;grid-template-columns:44px 1fr;gap:12px;align-items:center;padding:12px 14px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);text-decoration:none;color:var(--text)}
.prose .vid .pl{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:rgba(224,89,77,.14);box-shadow:inset 0 0 0 1px var(--red)}
.prose .vid .pl svg{width:16px;height:16px;margin-left:3px}
.prose .vid b{display:block;font-weight:600;font-size:15px}
.prose .vid span{font-size:14px;color:var(--text-2)}
.prose .vid:hover,.prose .vid:focus-visible{outline:none;box-shadow:inset 0 0 0 1px var(--gold)}
.prose img.wvi{display:inline-block;width:20px;height:20px;border-radius:2px;vertical-align:-5px;margin-right:5px;box-shadow:0 0 0 1px var(--gold-dim)}
.prose section{display:flex;flex-direction:column;gap:0;scroll-margin-top:16px}
.prose h2{font-family:var(--display);font-weight:700;font-size:27px;line-height:1.2;margin:0 0 12px;text-wrap:balance;display:flex;align-items:center;gap:12px}
.prose h2::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--gold-dim),transparent)}
.prose h3{font-family:var(--display);font-weight:700;font-size:20px;line-height:1.25;margin:22px 0 8px;color:var(--text)}
.prose p,.prose li{max-width:74ch}
.prose p{margin:0 0 12px}
.prose ul,.prose ol{margin:0 0 14px;padding-left:22px}
.prose li{margin:5px 0}
.prose li::marker{color:var(--gold-dim)}
.prose strong{font-weight:600;color:#f6efdf}
.prose code{font-size:.92em;background:var(--raised);padding:1px 5px;border-radius:3px}
.prose blockquote{margin:0 0 12px;padding:4px 14px;border-left:3px solid var(--gold);color:var(--text-2)}
.prose .tbl{--cut:9px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);margin:4px 0 16px;overflow-x:auto}
.prose table{border-collapse:collapse;width:100%;font-size:14.5px;font-variant-numeric:tabular-nums}
.prose th,.prose td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);vertical-align:top}
.prose th{font-weight:600;color:var(--text-2);background:var(--raised);font-size:13.5px}
.prose .tbl:has(th:nth-child(12)) th,.prose .tbl:has(th:nth-child(12)) td{padding:8px 4px;text-align:center}
.prose .tbl:has(th:nth-child(12)) th:first-child,.prose .tbl:has(th:nth-child(12)) td:first-child{text-align:left;padding-left:12px}
.prose .tbl,.crail-wrap{scrollbar-width:thin;scrollbar-color:#33476b transparent}
.prose tr:last-child td{border-bottom:0}
.prose td img.ui{display:inline-block;width:20px;height:20px;border-radius:2px;vertical-align:-5px;margin-right:5px;box-shadow:0 0 0 1px var(--gold-dim)}
.prose td img.um{box-shadow:0 0 0 1px var(--red)}
.prose td img.wi{display:inline-block;width:26px;height:26px;border-radius:2px;vertical-align:-8px;margin-right:8px;box-shadow:0 0 0 1px var(--gold-dim)}
.prose .eco{display:inline-flex;align-items:center;gap:4px;margin-right:8px;white-space:nowrap}
.prose .eco img{width:18px;height:18px;border-radius:2px}
.prose .db{display:block;height:5px;margin-top:5px;background:rgba(255,255,255,.06);border-radius:0 3px 3px 0;min-width:40px;max-width:180px}
.prose .db i{display:block;height:100%;border-radius:0 3px 3px 0}
.prose .verdict{display:inline-block;font-size:13px;padding:1px 8px;border-radius:3px}
.prose .nw{white-space:nowrap}
.prose img.ei{display:inline-block;width:16px;height:16px;border-radius:2px;vertical-align:-3px;margin:0 2px}
.prose .v-yes{background:rgba(79,181,117,.18);color:#bfe6cc}
.prose .v-no{background:rgba(224,89,77,.18);color:#f3b9b2}
.prose .v-mid{background:rgba(215,171,85,.16);color:#ecd29b}
.prose details.raw{margin:-6px 0 16px}
.prose details.raw summary{cursor:pointer;color:var(--text-2);font-size:14px;width:max-content}
.prose details.raw[open] summary{margin-bottom:8px}
.prose img{max-width:100%;height:auto}
/* charts */
.prose .pc{--cut:9px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);padding:16px 18px 14px;margin:4px 0 14px;display:flex;flex-direction:column;gap:10px}
.prose .pc h4{margin:0;font-size:14px;font-weight:600;color:var(--text-2)}
.prose .pc .key{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--text-2)}
.prose .pc .key span{display:inline-flex;align-items:center;gap:6px}
.prose .pc .key i{display:inline-block;width:12px;height:12px;border-radius:2px}
.prose .pc .key i.tick{width:3px;height:14px;border-radius:1px}
.prose .pc .note{font-size:13px;color:var(--text-2);margin:0}
.pc .hb{display:grid;grid-template-columns:minmax(120px,170px) 1fr 70px;gap:10px;align-items:center}
.pc .hb .t{height:20px;background:rgba(255,255,255,.05);border-radius:0 4px 4px 0;position:relative}
.pc .hb .t i{position:absolute;left:0;top:0;bottom:0;border-radius:0 4px 4px 0}
.pc .hb b{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.pc .hb small{color:var(--text-2);font-weight:400}
.pc .hb.thin{opacity:.6}
.pc .hb.w{grid-template-columns:64px 1fr 70px}
.pc .wl{display:inline-flex;align-items:center;gap:8px;font-size:14px}
.pc .wl img{width:24px;height:24px;border-radius:2px;box-shadow:0 0 0 1px var(--gold-dim)}
.pc .stack{display:flex;height:18px;gap:2px}
.pc .stack i{display:block;height:100%}
.pc .stack i:last-child{border-radius:0 4px 4px 0}
.pc .iqr{position:absolute;top:50%;height:10px;margin-top:-5px;background:linear-gradient(var(--text),var(--text)) center/100% 2px no-repeat;border-left:2px solid var(--text);border-right:2px solid var(--text);box-sizing:border-box}
.pc .tk{position:absolute;top:-3px;bottom:-3px;width:3px;border-radius:1px}
.pc .cols{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(26px,1fr);gap:6px;align-items:end;overflow-x:auto;padding-bottom:2px}
.pc .col{display:flex;flex-direction:column;align-items:center;gap:4px;min-width:26px}
.pc .col .bx{height:130px;width:100%;display:flex;align-items:flex-end;justify-content:center;gap:2px}
.pc .col .bx i{display:block;width:min(14px,40%);border-radius:3px 3px 0 0}
.pc .col .bw{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:3px;width:100%}
.pc .col .bw i{width:14px;flex:none}
.pc .col .bx i.na{background:repeating-linear-gradient(135deg,var(--line) 0 3px,transparent 3px 6px);height:100%;opacity:.55}
.pc .col b{font-size:11.5px;font-weight:600;color:var(--text-2);font-variant-numeric:tabular-nums;white-space:nowrap}
.pc .col img{width:24px;height:24px;border-radius:2px;box-shadow:0 0 0 1px var(--gold-dim)}
.pc .col span{font-size:12px;color:var(--text-2)}
@media (max-width:600px){
.pc .cols{display:flex;flex-direction:column;align-items:stretch;gap:5px;overflow:visible}
.pc .col{display:grid;grid-template-columns:24px 22px 1fr;align-items:center;gap:8px;min-width:0}
.pc .col img{order:1}
.pc .col>span:not(.bx){order:2;text-align:right}
.pc .col .bx{order:3;height:auto!important;width:100%;display:flex;flex-direction:column;align-items:flex-start;gap:2px}
.pc .col .bx i{height:7px!important;width:var(--v)!important;max-width:100%;border-radius:0 3px 3px 0}
.pc .col .bx i.na{width:100%!important}
.pc .col .bw{height:auto!important;width:100%;flex-direction:row-reverse;justify-content:flex-end;align-items:center;gap:6px}
.pc .col .bw i{height:10px!important;width:var(--v)!important;flex:none!important;border-radius:0 3px 3px 0}
}
.prose .tbl.stack{overflow:visible}
.prose .tbl.stack table,.prose .tbl.stack tbody,.prose .tbl.stack tr,.prose .tbl.stack td{display:block;width:auto}
.prose .tbl.stack thead{display:none}
.prose .tbl.stack tr{padding:11px 14px 9px;border-bottom:1px solid var(--line)}
.prose .tbl.stack tr:last-child{border-bottom:0}
.prose .tbl.stack td{border:0;padding:3px 0 3px calc(38% + 10px);position:relative;min-height:1.5em;overflow-wrap:anywhere}
.prose .tbl.stack td::before{content:attr(data-label);position:absolute;left:0;top:4px;width:38%;color:var(--text-2);font-size:12.5px;line-height:1.45}
.prose .tbl.stack td:first-child{font-weight:600;font-size:15.5px;padding:0 0 6px;color:var(--text)}
.prose .tbl.stack td:first-child::before{content:none}
.prose .tbl.stack td:empty{display:none}
.prose .tbl.stack .db{max-width:none}
@media (max-width:700px){
  .pc .hb{grid-template-columns:96px 1fr 58px;gap:8px}
  .prose th,.prose td{padding:7px 9px}
  .prose h2{font-size:23px}
}
.prose p > img, .prose li > img{display:block;max-width:100%;height:auto;margin:10px 0 4px;border-radius:4px;box-shadow:0 0 0 1px var(--line),0 8px 24px rgba(0,0,0,.35)}
.prose p > img + em, .prose p > img ~ em{display:block;font-style:normal;font-size:13.5px;color:var(--text-2);margin-bottom:6px}
.prose .medals{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));grid-auto-rows:1fr;gap:14px;margin:4px 0 0}
.prose .medal{display:flex;flex-direction:column;align-items:center;text-align:center;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);border-radius:4px;padding:16px 20px 18px}
.prose .medal>img{width:72px;height:96px;flex:none;margin:8px 0 6px;filter:drop-shadow(0 3px 6px rgba(0,0,0,.45))}
.prose .medal p{margin:0;font-size:15px;line-height:1.5}
.prose .medal p.mt{font-family:var(--display);color:var(--gold);font-size:21px;line-height:1.2}
.prose .medal p.mw{margin:0 0 8px;font-size:15.5px}
.prose .medal p.mx{text-align:left;max-width:36ch}
@media (max-width:700px){.prose .medals{grid-auto-rows:auto}
  .prose .medal{display:grid;grid-template-columns:60px 1fr;grid-template-areas:"img t" "img w" "img x";column-gap:14px;align-items:start;text-align:left;padding:14px 16px 14px 10px}
  .prose .medal>img{grid-area:img;width:60px;height:80px;margin:2px 0 0}
  .prose .medal p.mt{grid-area:t;font-size:19px}.prose .medal p.mw{grid-area:w;margin:2px 0 5px}.prose .medal p.mx{grid-area:x}}
.prose .shots{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}
.prose .shots figure{margin:0;display:flex;flex-direction:column;gap:6px}
.prose .shots figure>img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;margin:0;border-radius:4px;box-shadow:0 0 0 1px var(--line),0 8px 24px rgba(0,0,0,.35)}
.prose .shots figcaption{font-size:14px;line-height:1.45;color:var(--text-2)}
.prose .shots figcaption b{color:var(--gold);font-weight:600}
.prose .lkwrap{overflow-x:auto;scrollbar-width:thin;scrollbar-color:#33476b transparent}
.prose .lkr{display:grid;grid-template-columns:repeat(9,minmax(0,1fr)) 30px repeat(9,minmax(0,1fr));gap:4px;align-items:end;padding-top:4px}
.prose .lkcol{display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0}
.prose .lkcol b{font-size:12.5px;font-weight:600;color:var(--text-2);font-variant-numeric:tabular-nums}
.prose .lkcol.hot b{color:#ff7a6e}
.prose .lkcol .lb{display:flex;align-items:flex-end;width:60%;max-width:24px;height:96px;background:rgba(143,187,227,.05);border-radius:2px}
.prose .lkcol .lb i{display:block;width:100%;background:var(--gold-dim);border-radius:2px 2px 0 0}
.prose .lkcol.hot .lb i{background:#e0594d}
.prose .lkcol img{width:100%;max-width:30px;aspect-ratio:1;height:auto;border-radius:2px;box-shadow:0 0 0 1px var(--gold-dim);margin:0}
.prose .lkcol .n{font-size:12.5px;font-weight:700;color:var(--text)}
.prose .lkcol.gate{justify-content:flex-end}
.prose .lkcol.gate svg{width:22px;height:22px}
.prose .lkcol.gate .n{font-size:10.5px;color:var(--gold-dim)}
@media (max-width:600px){.prose .lkr{grid-template-columns:repeat(10,minmax(0,1fr));row-gap:14px}.prose .lkcol .lb{height:70px}.prose .lkcol b{font-size:11px}.prose .shots{grid-template-columns:1fr}}
.prose details.why{--cut:8px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);padding:0 16px;margin:4px 0 6px}
.prose details.why>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:10px;padding:12px 0;font-weight:600;color:var(--gold)}
.prose details.why>summary::-webkit-details-marker{display:none}
.prose details.why>summary::before{content:"";flex:none;width:9px;height:9px;border-right:2px solid var(--gold);border-bottom:2px solid var(--gold);transform:rotate(-45deg);transition:transform .15s}
.prose details.why[open]>summary::before{transform:rotate(45deg)}
.prose details.why>summary:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.prose details.why[open]{padding-bottom:14px}
.prose details.why[open]>summary{border-bottom:1px solid var(--line);margin-bottom:12px}
@media (prefers-reduced-motion:reduce){.prose details.why>summary::before{transition:none}}
.prose ol.cl{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:8px}
.prose ol.cl li{display:grid;grid-template-columns:30px 1fr;gap:10px;align-items:start;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);padding:10px 12px;border-radius:3px;line-height:1.45}
.prose ol.cl li img{width:30px;height:30px;border-radius:3px;box-shadow:0 0 0 1px var(--gold-dim)}
.prose .chat{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px}
.prose .chat .ph{display:flex;flex-direction:column;gap:4px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);border-left:3px solid var(--gold);padding:9px 12px;border-radius:2px}
.prose .chat q{quotes:none;font-family:"Golos Text",sans-serif;font-weight:700;color:var(--text);font-size:16.5px}
.prose .chat .ph span{font-size:13.5px;color:var(--text-2)}
.prose h3 .hi,.prose h3 img.hi{display:inline-flex;width:26px;height:26px;vertical-align:-5px;margin-right:9px;border-radius:3px;box-shadow:0 0 0 1px var(--gold-dim)}
.prose h3 span.hi svg{width:26px;height:26px}
"""

# on a narrow screen a table that does not fit turns into stacked cards (first cell is the title, the rest get their column name)
STACK_JS = """<script>(()=>{const mq=matchMedia('(max-width:700px)');
function fit(){document.querySelectorAll('.prose .tbl').forEach(w=>{w.classList.remove('stack');if(!mq.matches||!w.offsetParent)return;if(w.scrollWidth>w.clientWidth+1)w.classList.add('stack');});}
fit();addEventListener('load',fit);addEventListener('resize',fit);document.addEventListener('toggle',fit,true);if(document.fonts)document.fonts.ready.then(fit);})();</script>"""

PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Philosopher:wght@400;700&family=Golos+Text:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* Night map, reading pages: nav pills, a quiet hero, sections under gold rules; tables and charts sit on chamfered panels. */
{night_css}{prose_css}
</style>
</head>
<body>
<main>
{nav}
<div class="prose">
{body}
</div>
<footer>
{footer}
</footer>
</main>
</body>
</html>
"""

TELEGRAM = 'Есть предложения, как улучшить гайд? Пишите в Telegram: <a href="https://t.me/rarealmatysnowflake">@rarealmatysnowflake</a>.'

# ---------- icons ----------
UNIT_ICON = {
    "Aqua Spirit": "BTNSummonWaterElemental.png", "Oceanus": "BTNSeaElemental.png", "Prisoner": "BTNCagedIllidan.png", "Maverick": "BTNDragonHawk.png",
    "Novice": "BTNBloodElfPeasant.png", "Crusader": "BTNstromgardefootman.png", "Mr_Dick": "custom_h11H.png", "Komodo": "BTNSnapDragon.png",
    "Trident": "BTNNagaMyrmidon.png", "Meat Wagon": "BTNMeatWagon.png", "War Machine": "BTNInfernalCannon.png", "Nightmare": "BTNFacelessOne.png",
    "Doppelganger": "BTNDoppelganger.png", "Infantry": "BTNRifleman.png", "Pyro": "BTNChaosSpaceOrc.png", "Lord of Death": "BTNEredarWarlockPurple.png",
    "Watcher": "BTNScout.png", "Violet": "BTNRavenForm.png", "Knight": "BTNKnight.png", "Cavalier": "BTNBanditLord.png", "Orc Warrior": "BTNGrunt.png",
    "Polar Bear": "BTNFrostBear.png", "Sentry": "BTNHuntress.png", "Machine Turret": "BTNTurret.png", "Goblin Scientist": "BTNGoblinSapper.png",
    "Steamroller": "BTNGoblinSteamroller.png", "Tempest": "BTNGoblinZeppelin.png", "Leviathan": "BTNUndeadAirBarge.png", "Phantom": "BTNVoidWalker.png",
    "Ent": "BTNEnt.png", "Archer": "BTNHighElvenArcher.png", "Tribesman": "BTNHeadhunter.png", "Flying Machine": "BTNFlyingMachine.png",
    "Young Witch Doctor": "BTNOrcWarlockRed.png", "Overseer": "BTNObsidianStatue.png", "Tree of Travel": "BTNAncientOfLore.png",
    "Bone Warrior": "BTNSkeletonWarrior.png", "Sprite": "BTNFaerieDragon.png", "Thunderbird": "BTNChimaera.png", "Cyborg": "BTNArmorGolem.png",
    "Medicine Man": "BTNWitchDoctor.png", "Ranger": "BTNArcher.png", "Troll Fighter": "BTNForestTroll.png", "Disciple": "BTNBanditMage.png",
    "Captain": "BTNSpellBreaker.png", "Dragon Hawk": "BTNGryphonAviary.png", "Bottom Feeder": "BTNLobstrokkRed.png", "Peasant": "BTNPeasant.png",
    "Acolyte": "BTNAcolyte.png", "Gateguard": "BTNFelGuard.png", "Spawn of Dragon": "BTNBlueDragonSpawn.png", "Orc Warchief": "BTNChaosWarlord.png",
}
UNIT_ICON.update({k: v for k, v in {"Proton": "BTNWispSplode.png", "Orc Warchief": "BTNChaosWarlord.png", "Gateguard": "BTNFelGuard.png", "Flying Machine": "BTNFlyingMachine.png", "Bone Warrior": "BTNSkeletonWarrior.png", "Nightmare": "BTNFacelessOne.png", "Knight": "BTNKnight.png", "Mr_Dick": "custom_h11H.png", "Outcast": "BTNDeepLordRevenant.png", "Spawn of Dragon": "BTNBlueDragonSpawn.png", "Aqua Spirit": "BTNSummonWaterElemental.png", "Servant": "BTNPeon.png", "Prisoner": "BTNCagedIllidan.png", "Ghoul": "BTNGhoul.png", "Troll Fighter": "BTNForestTroll.png", "Goblin Scientist": "BTNGoblinSapper.png", "Young Witch Doctor": "BTNOrcWarlockRed.png", "Watcher": "BTNScout.png", "Ent": "BTNEnt.png", "Orc Warrior": "BTNGrunt.png", "Novice": "BTNBloodElfPeasant.png", "Captain": "BTNSpellBreaker.png", "Infantry": "BTNRifleman.png", "Colt": "BTNHippogriff.png", "Medicine Man": "BTNWitchDoctor.png", "Mudman": "BTNRockGolem.png", "Tuskarr": "BTNTuskaarBrown.png", "Archer": "BTNHighElvenArcher.png", "Zombie": "BTNZombie.png", "Overseer": "BTNObsidianStatue.png", "Orc Warlock": "BTNChaosWarlockGreen.png", "Yggdrasil": "BTNTreeOfLife.png", "Peasant": "BTNPeasant.png", "Meat Wagon": "BTNMeatWagon.png", "Young Frost Dragon": "BTNBlueDragonRoost.png", "Priest": "BTNPriest.png", "Carrion Spitter": "BTNCryptFiend.png", "Polar Bear": "BTNFrostBear.png", "Disciple": "BTNBanditMage.png", "Ranger": "BTNArcher.png", "Guardian of Death": "BTNPitLord.png", "Ice Troll": "BTNIceTrollShadowPriest.png", "Necromancer": "BTNNecromancer.png", "Acolyte": "BTNAcolyte.png", "Tribesman": "BTNHeadhunter.png", "Mermaid": "BTNSeaWitch.png", "DSG": "BTNHeroAvatarOfFlame.png", "Sentry": "BTNHuntress.png", "Wandigoo": "BTNWendigo.png", "Steamroller": "BTNGoblinSteamroller.png", "Harpy": "BTNHarpy.png", "Komodo": "BTNSnapDragon.png", "Sea Giant": "BTNSeaGiantGreen.png", "Minotaur": "BTNTauren.png", "Wanderer": "BTNShade.png", "Cyborg": "BTNArmorGolem.png", "Moon Guard": "BTNAssassin.png", "Grizzly": "BTNGrizzlyBear.png", "Silithid Mindslayer": "BTNNerubianSniper.png", "Harlot": "BTNDemoness.png", "Seer of Darkness": "BTNNetherDragon.png", "Wyvern": "BTNWyvern.png", "Specter": "BTNBanshee.png", "Machine Turret": "BTNTurret.png", "Tempest": "BTNGoblinZeppelin.png", "Bottom Feeder": "BTNLobstrokkRed.png", "Goblin Brawler": "BTNGreedisGood2.png", "Apparition": "BTNSpiritWyvern.png", "Dragon Hawk": "BTNGryphonAviary.png", "Tree of Travel": "BTNAncientOfLore.png", "Sprite": "BTNFaerieDragon.png", "Hatchling": "BTNMurgalSlave.png", "Halfbreed": "BTNDruidOfTheClaw.png", "Egg Sack": "BTNPhoenixEgg.png", "Footman": "BTNFootman.png", "Phantom": "BTNVoidWalker.png", "Gnoll Warrior": "BTNGnoll.png", "Lord of Death": "BTNEredarWarlockPurple.png", "Ogre Basher": "BTNOgre.png", "Neotank": "BTNSteamTank.png", "Peewee": "BTNFootman.png", "Raider": "BTNRaider.png", "Druid": "BTNDruidOfTheTalon.png", "Geomancer": "BTNKoboldGeomancer.png", "Dark Priest": "BTNPriest.png", "Frost Wolf": "BTNTimberWolf.png"}.items() if k not in UNIT_ICON})  # every builder unit from the stats page
NICK = {  # spoken names, in the forms the guide uses, -> unit
    "вода": "Aqua Spirit", "воду": "Aqua Spirit", "водой": "Aqua Spirit", "ап вода": "Oceanus",
    "клетка": "Prisoner", "клетку": "Prisoner", "клеткой": "Prisoner", "клетки": "Prisoner", "маврик": "Maverick",
    "крузики": "Novice", "крузиков": "Novice", "крузиками": "Novice", "ап крузики": "Crusader",
    "осы": "Mr_Dick", "ос": "Mr_Dick", "осами": "Mr_Dick", "ап осы": "Mr_Dick",
    "komodo": "Komodo", "селёдка": "Trident",
    "каты": "Meat Wagon", "катов": "Meat Wagon", "ап каты": "War Machine", "ап катов": "War Machine",
    "допли": "Nightmare", "доплями": "Nightmare", "доплей": "Nightmare",
    "снайперы": "Infantry", "снайперов": "Infantry", "пирики": "Pyro", "пириков": "Pyro",
    "хадес": "Lord of Death", "хадеса": "Lord of Death",
    "совы": "Watcher", "совами": "Watcher", "фиолетки": "Violet", "фиолеток": "Violet", "фиолетка": "Violet",
    "кони": "Knight", "конь": "Knight", "коня": "Knight", "конями": "Knight", "коней": "Knight",
    "орки": "Orc Warrior", "мишка": "Polar Bear", "мишку": "Polar Bear", "мишки": "Polar Bear",
    "луны": "Sentry", "лунами": "Sentry", "турели": "Machine Turret", "турелями": "Machine Turret",
    "муты": "Goblin Scientist", "мутов": "Goblin Scientist", "мутами": "Goblin Scientist", "стимы": "Steamroller", "стимов": "Steamroller",
    "дирики": "Tempest", "фанты": "Phantom", "дубы": "Ent", "арчи": "Archer", "хусики": "Tribesman", "вертолёт": "Flying Machine",
    "хил аура": "Young Witch Doctor", "лайфстил аура": "Overseer", "китайское медло": "Tree of Travel",
    "ап конь": "Cavalier", "ап стимы": "-", "ап мишки": "-", "ап фанты": "-", "ап дирики": "Leviathan",
    "скелетик": "Bone Warrior", "скелетики": "Bone Warrior", "тандыр": "Thunderbird", "крог": "Cyborg",
    "комодо": "Komodo", "чиф": "Orc Warchief", "чифа": "Orc Warchief", "форсакены": "Outcast", "форсакен": "Outcast", "медицина": "Medicine Man",
}
MERC = {  # send units, used only in columns about what is sent
    "колесницы": "chariot", "колесницами": "chariot", "commander": "commander", "виверны": "wyvern", "виверн": "wyvern",
    "драконы за 100": "whelp", "дракончики": "whelp", "варлок": "warlock", "варлоки": "warlock", "каты": "ballista",
    "катапульты": "ballista", "корабли": "orcishdestroyership", "бегемот": "behemoth", "бегемоты": "behemoth", "бегемотов": "behemoth",
    "демон": "demon", "демона": "demon", "кракен": "kraken", "кракенов": "kraken", "кряк": "kraken", "шаманов": "shaman",
    "орки": "warrior", "орков": "warrior", "лучники": "bowman", "hermit": "hermit",
    "кракены": "kraken", "демоны": "demon", "демонов": "demon", "чёрные драконы": "blackdragon", "чёрный дракон": "blackdragon", "шаманы": "shaman", "шаман": "shaman", "furbolg": "furbolg", "ballista": "ballista",
}
WORD = "A-Za-zА-Яа-яЁё_"


def _alt(keys):
    return re.compile("(?<![" + WORD + "])(" + "|".join(re.escape(k) for k in sorted(keys, key=len, reverse=True)) + ")(?![" + WORD + "])", re.I)


RX_NICK = _alt(list(NICK) + [k for k in UNIT_ICON if k != "Captain"])
RX_MERC = _alt(MERC)


def text_sub(h, rx, fn):
    """apply a regex substitution only to text outside tags"""
    return re.sub(r"(<[^>]+>)|([^<]+)", lambda m: m.group(1) or rx.sub(fn, m.group(2)), h)


def unit_icons(cell, up, merc):
    seen = set()

    def fn(m):
        w = m.group(1); k = w.lower()
        if merc:
            f = MERC.get(k)
            if not f or f in seen: return w
            seen.add(f)
            return f'<span class="nw"><img class="ui um" src="{up}new/i/merc_{f}.png" alt="" width="20" height="20">{w}</span>'
        u = NICK.get(k) or next((n for n in UNIT_ICON if n.lower() == k), None)
        f = UNIT_ICON.get(u)
        if not f or u in seen: return w
        seen.add(u)
        return f'<span class="nw"><img class="ui" src="{up}icons/{f}" alt="" width="20" height="20">{w}</span>'
    out = text_sub(cell, RX_MERC if merc else RX_NICK, fn)
    if not merc and "Captain" not in seen:  # the unit, not a nickname like Captain[V]: only when a number follows
        out = text_sub(out, re.compile(r"(?<![A-Za-z\[])(Captain)(?= \d)"), lambda m: f'<span class="nw"><img class="ui" src="{up}icons/{UNIT_ICON["Captain"]}" alt="" width="20" height="20">Captain</span>')
    return out


TERM = {  # roles, attack and armor types -> icon in docs/icons
    "стенка": "role_wall", "настрел": "role_dps", "ауры и поддержка": "role_aura", "аура и поддержка": "role_aura",
    "дебаферы": "role_debuff", "дебафер": "role_debuff",
    "колющая": "atk_pierce", "колющий": "atk_pierce", "колющего": "atk_pierce", "пирс": "atk_pierce",
    "обычная": "atk_normal", "обычный": "atk_normal",
    "магическая": "atk_magic", "магия": "atk_magic", "магический": "atk_magic", "магией": "atk_magic",
    "осадная": "atk_siege", "осадный": "atk_siege", "осада": "atk_siege", "осадой": "atk_siege", "хаос": "atk_chaos",
    "лёгкая": "arm_light", "средняя": "arm_medium", "тяжёлая": "arm_heavy", "укреплённая": "arm_fort", "без брони": "arm_none",
}
RX_TERM = _alt(TERM)


PROSE_RX = re.compile(r"(?<![" + WORD + r"])((?:колющ|обычн|магическ|осадн)\w*\s+(?:урон|атак)\w*|(?:лёгк|средн|тяжёл|укреплённ)\w*\s+брон\w*|без брони|пирс\w*|маги(?:я|ю|ей)|осад(?:а|у|ой|ы))(?![" + WORD + r"])", re.I)
PROSE_STEM = [("колющ", "atk_pierce"), ("пирс", "atk_pierce"), ("обычн", "atk_normal"), ("магическ", "atk_magic"), ("маги", "atk_magic"), ("осад", "atk_siege"),
              ("лёгк", "arm_light"), ("средн", "arm_medium"), ("тяжёл", "arm_heavy"), ("укреплённ", "arm_fort"), ("без брони", "arm_none")]


def prose_terms(h, up):
    """attack and armor phrases in running text get their icon once per paragraph or list item"""
    seen = set()

    def fn(m):
        w = m.group(1); f = next((v for k, v in PROSE_STEM if w.lower().startswith(k)), None)
        if not f or f in seen: return w
        seen.add(f)
        return f'<span class="nw"><img class="ui ut" src="{up}icons/{f}.png" alt="" width="20" height="20">{w}</span>'
    return text_sub(h, PROSE_RX, fn)


def term_icons(cell, up):
    seen = set()

    def fn(m):
        w = m.group(1); f = TERM.get(w.lower())
        if not f or f in seen: return w
        seen.add(f)
        return f'<span class="nw"><img class="ui ut" src="{up}icons/{f}.png" alt="" width="20" height="20">{w}</span>'
    return text_sub(cell, RX_TERM, fn)


# ---------- resources in running text: «2 виспа», «3 апа ламбера», «500 золота», «1 500 ламбера», «чемп +90», prices in brackets ----------
_N = r"\d{1,3}(?:[  ]\d{3})+|\d+"
RES_RX = re.compile(
    r"(?<![\w\d/.,+\-])(?P<sign>\+)?(?P<n1>" + _N + r")(?:(?P<mid>\s+(?:до|или)\s+)(?P<n2>" + _N + r"))?\s+(?P<word>висп(?:а|ов|ами)?|ап(?:а|ов)?\s+ламбера|золот(?:а|ом)|ламб(?:ера|а))(?![\w])",
    re.I)
CHAMP_RX = re.compile(r"(?<![\w])(?P<w>чемп)\s+\+(?P<n>" + _N + r")(?![\d])", re.I)
MERC_ONLY = r"бегемот\w*|демон\w*|кракен\w*|варлок\w*|шаман\w*|дракончик\w*|виверн\w*|колесниц\w*|катапульт\w*|корабл\w*|чёрн\w+ дракон\w*|Hermit|Warrior|Bowman|Commander|Furbolg|Black Dragon|Chariot|Behemoth|Kraken|Demon|Shaman|Wyvern|Whelp|Warlock|Ballista"
MERC_PRICE_RX = re.compile(r"(?P<name>(?<![\w])(?:" + MERC_ONLY + r"))\s+\((?P<n>" + _N + r")\)", re.I)
UNIT_PRICE_RX = re.compile(r"(?P<name>(?<![\w])[A-Z][A-Za-z_\\]+(?: [A-Z][A-Za-z_\\]+){0,3})\s+\((?P<n>" + _N + r")\)")
_RES_ICON = {"висп": ("wisp", "виспов"), "ап": ("lumberup", "апов ламбера"), "золот": ("gold", "золота"), "ламб": ("lumber", "ламбера")}
_SKIP_RX = re.compile(r"<(h[1-6]|a|script|style|nav|summary|code|figure|button)\b.*?</\1>|<div class=\"chat\">.*?</div>\s*</div>\s*</div>|<q\b.*?</q>", re.S)


UNIT_PRICE_OK = None  # filled lazily from UNIT_ICON plus upgrade names


def _unit_ok():
    global UNIT_PRICE_OK
    if UNIT_PRICE_OK is None:
        UNIT_PRICE_OK = set(UNIT_ICON) | {"Pyro", "Destroyer", "Doppelganger", "Krogoth", "Mutant", "Thunderbird", "Trident", "Maverick", "Oceanus", "Crusader", "Violet",
                                          "Cavalier", "War Machine", "Leviathan", "Dark Mage", "Fire Archer", "Skeletor", "Capture Flag", "Zeus", "Dwarven Engineer",
                                          "Tree of Time", "Hades", "Mr\\_Dick", "Mr_Dick", "Tree of Travel", "Nightmare", "Harbinger", "Dragon Aspect", "Forsaken One", "Greymane"}
    return UNIT_PRICE_OK


def _ri(up, f, alt):
    return f'<img class="ei" src="{up}new/i/{f}.png" alt="{alt}" title="{alt}">'


def res_text(t, up):
    def fn(m):
        w = m.group("word").lower()
        f, alt = next(v for k, v in _RES_ICON.items() if w.startswith(k))
        num = (m.group("sign") or "") + m.group("n1") + ((m.group("mid") + m.group("n2")) if m.group("n2") else "")
        return f'<span class="nw">{_ri(up, f, alt)}{num}</span>'
    t = RES_RX.sub(fn, t)
    t = CHAMP_RX.sub(lambda m: f'<span class="nw">{_ri(up, "champ", "чемп")}+{m.group("n")}</span>', t)
    t = MERC_PRICE_RX.sub(lambda m: f'{m.group("name")} (<span class="nw">{_ri(up, "lumber", "ламбера")}{m.group("n")}</span>)', t)
    t = UNIT_PRICE_RX.sub(lambda m: f'{m.group("name")} (<span class="nw">{_ri(up, "gold", "золота")}{m.group("n")}</span>)' if m.group("name") in _unit_ok() else m.group(0), t)
    return t


def res_icons(body, up):
    """apply res_text to text outside tags, skipping headings, links, scripts, charts, chat phrases and quotes"""
    # a price in brackets right after a unit or merc icon: gold for units, lumber for mercs
    body = re.sub(r'(<span class="nw"><img class="ui( um)?"[^>]*>[^<]+</span>)\s+\((' + _N + r')\)',
                  lambda m: m.group(1) + f' (<span class="nw">{_ri(up, "lumber" if m.group(2) else "gold", "ламбера" if m.group(2) else "золота")}{m.group(3)}</span>)', body)
    out, pos = "", 0
    for m in _SKIP_RX.finditer(body):
        out += text_sub(body[pos:m.start()], re.compile(r"[\s\S]+"), lambda x: res_text(x.group(0), up)) + m.group(0)
        pos = m.end()
    return out + text_sub(body[pos:], re.compile(r"[\s\S]+"), lambda x: res_text(x.group(0), up))


def unit_price_icons(cell, up):
    """«Mr_Dick (60)» in unit tables: the bracket price is gold"""
    return text_sub(cell, UNIT_PRICE_RX, lambda m: f'{m.group("name")} (<span class="nw">{_ri(up, "gold", "золота")}{m.group("n")}</span>)')


def eco_icons(up, wisp=None, lum=None):
    out = ""
    if wisp is not None: out += f'<span class="eco"><img src="{up}new/i/wisp.png" alt="виспы">{wisp}</span>'
    if lum is not None: out += f'<span class="eco"><img src="{up}new/i/lumberup.png" alt="апы ламбера">{lum}</span>'
    return out


# ---------- table helpers ----------
def strip(h): return html.unescape(re.sub("<[^>]+>", "", h)).strip()


def parse_table(t):
    head = [strip(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
    rows = [re.findall(r"<td[^>]*>(.*?)</td>", r, re.S) for r in re.findall(r"<tr>(.*?)</tr>", t, re.S)]
    return head, [r for r in rows if r]


def build_table(head, rows, aligns=None):
    h = "<table><thead><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in head) + "</tr></thead><tbody>"
    lab = lambda i: html.escape(strip(head[i]), quote=True) if i < len(head) else ""
    for r in rows: h += "<tr>" + "".join(f'<td data-label="{lab(i)}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
    return '<div class="tbl chamfer">' + h + "</tbody></table></div>"


def num(s):
    m = re.search(r"\d[\d  ]*", s)
    return int(re.sub(r"\D", "", m.group(0))) if m else None


def share(s):
    """'38% (134 из 350)' -> .38, '5 из 26' -> 5/26, else None"""
    s = strip(s)
    m = re.match(r"^\D{0,3}?(\d+)%", s)
    if m: return int(m.group(1)) / 100
    m = re.match(r"^(\d+) из (\d+)", s)
    if m and int(m.group(2)): return int(m.group(1)) / int(m.group(2))
    return None


WAVE_HEAD = ("Волна", "Волны", "К началу волны", "На волне", "На волну", "К концу волны")


def wave_icon(cell, up):
    n = num(strip(cell)) if re.match(r"^\s*\d", strip(cell)) else None
    if not n or not 1 <= n <= 20: return cell
    return f'<span class="nw"><img class="wi" src="{up}new/i/wave{n:02d}.png" alt="" width="26" height="26">{cell}</span>'


def bar_colour(hd):
    h = hd.lower()
    if "общий поток" in h or "пабы" in h: return C_BLUE
    if "берут" in h or "чемп" in h or "доля" in h or "побед" in h: return C_GOLD
    return C_RED


def enhance_table(t, up):
    head, rows = parse_table(t)
    if not head: return t
    merc_cols = {i for i, hd in enumerate(head) if "шлют" in hd.lower() or "слать" in hd.lower()}
    # data bars for share columns
    bars = {}
    for i, hd in enumerate(head):
        if i == 0: continue
        vals = [share(r[i]) for r in rows if i < len(r)]
        got = [v for v in vals if v is not None]
        if len(got) >= max(3, 0.6 * len(rows)): bars[i] = max(got) or 1
    top = max(bars.values()) if bars else 1
    for r in rows:
        for i, c in enumerate(r):
            hd = head[i] if i < len(head) else ""
            if i == 0 and hd in WAVE_HEAD:
                c = wave_icon(c, up)
            m = re.fullmatch(r"\s*(\d+)/(\d+)\s*", strip(c))
            if m and "висп" in hd.lower():
                c = eco_icons(up, m.group(1), m.group(2))
            elif re.fullmatch(r"\s*\d+\s*", strip(c)) and re.match(r"^Висп", hd):
                c = eco_icons(up, wisp=strip(c))
            elif re.fullmatch(r"\s*\d+\s*", strip(c)) and re.match(r"^Ап(ы|ов) ламб", hd):
                c = eco_icons(up, lum=strip(c))
            elif not hd.startswith("Итог"):
                c = unit_icons(c, up, i in merc_cols)
                c = term_icons(c, up) if strip(c).lower() in TERM or strip(c).lower().split(":")[0] in TERM else prose_terms(c, up)
            if hd == "Итог" or hd.startswith("Итог"):
                s = strip(c).lower()
                cls = "v-no" if s.startswith("не ") else ("v-yes" if s.startswith("правда") else "v-mid")
                c = f'<span class="verdict {cls}">{c}</span>'
            if i in bars:
                v = share(r[i])
                if v is not None:
                    c += f'<span class="db" aria-hidden="true"><i style="width:{min(1, v) * 100:.1f}%;background:{bar_colour(hd)}"></i></span>'
            r[i] = c
    return build_table(head, rows)


# ---------- charts built from tables already in the markdown ----------
def esc(s): return html.escape(str(s), quote=True)


def pct(v): return f"{round(v * 100)}%"


def chart_champion(up):
    vals = [75, 75, 70, 63, 61, 42, 15, 57, 53, 21, 77, 74, 37, 61]  # same numbers as assets/champion.svg
    hi = {7, 10, 13}
    cols = "".join(f'<div class="col" title="Волна {w}: чемпа берут {v}%"><span class="bx" style="height:150px"><span class="bw" style="--v:{v}%;height:{v}%"><b>{v}%</b><i style="flex:1;background:{C_BLUE if w in hi else C_GOLD}"></i></span></span>'
                   f'<img src="{up}new/i/wave{w:02d}.png" alt=""><span>{w}</span></div>' for w, v in enumerate(vals, 1))
    return (f'<figure class="pc chamfer" style="margin:4px 0 14px"><h4>Доля сильных игроков, взявших чемпа, по волнам 1 до 14</h4>'
            f'<div class="key"><span><i style="background:{C_GOLD}"></i>берут чемпа</span><span><i style="background:{C_BLUE}"></i>волны 7, 10 и 13, где чемпа чаще пропускают</span></div>'
            f'<div class="cols" role="img" aria-label="Доля сильных игроков, взявших чемпа, по волнам 1 до 14">{cols}</div>'
            '<p class="note">Почти сотня реплеев хай игр.</p></figure>')


def chart_value_bins(head, rows):
    data = [(strip(r[0]), share(r[1]), strip(r[1])) for r in rows]
    mx = max(v for _, v, _ in data if v is not None)
    h = ""
    for k, v, raw in data:
        thin = "%" not in raw
        lab = raw.split(" (")[0] if not thin else f"{pct(v)}"
        h += (f'<div class="hb{" thin" if thin else ""}" title="{esc(raw)}"><span>вал {esc(k)}</span><span class="t"><i style="width:{v / mx * 100:.1f}%;background:{C_RED}"></i></span>'
              f'<b>{esc(lab)}</b></div>')
    return (f'<div class="pc chamfer"><h4>{esc(head[1])}</h4>{h}<p class="note">Бледная строка: всего 9 игроков.</p></div>')


def chart_gold(head, rows, up):
    idx = {h: i for i, h in enumerate(head)}
    data = []
    for r in rows:
        w = num(strip(r[0])); line = num(strip(r[idx["С линии"]])); bonus = num(strip(r[idx["Бонус за волну"]]))
        ch = num(strip(r[idx["Чемп"]])) or 0; tot = num(strip(r[idx["Итого за волну"]]))
        data.append((w, line, bonus, ch, tot))
    mx = max(d[4] for d in data)
    h = ""
    for w, line, bonus, ch, tot in data:
        seg = "".join(f'<i style="width:{v / mx * 100:.2f}%;background:{c}" title="{t}: {v}"></i>' for v, c, t in ((line, C_GOLD, "с линии"), (bonus, C_BLUE, "бонус за волну"), (ch, C_GREEN, "чемп")) if v)
        h += (f'<div class="hb w" title="Волна {w}: с линии {line}, бонус {bonus}, чемп {ch}, итого {tot}"><span class="wl"><img src="{up}new/i/wave{w:02d}.png" alt="">{w}</span>'
              f'<span class="stack">{seg}</span><b>{tot:,}</b></div>'.replace(",", " "))
    return (f'<div class="pc chamfer"><h4>Итого за волну, золото</h4><div class="key"><span><i style="background:{C_GOLD}"></i>с линии</span>'
            f'<span><i style="background:{C_BLUE}"></i>бонус за волну</span><span><i style="background:{C_GREEN}"></i>чемп</span></div>{h}'
            '<p class="note">На 20-й волне чемпа взять нельзя.</p></div>')


def chart_value(head, rows, up):
    data = []
    for r in rows:
        w = num(strip(r[0])); v = num(strip(r[1])); mn = strip(r[2]); rec = num(strip(r[3]))
        data.append((w, v, num(mn) if re.match(r"^\d", mn) else None, rec))
    mx = max(max(d[1], d[3]) for d in data) * 1.04
    h = ""
    for w, v, mn, rec in data:
        ticks = (f'<span class="tk" style="left:{mn / mx * 100:.2f}%;background:{C_RED}" title="минимум {mn}"></span>' if mn else "") + \
                f'<span class="tk" style="left:{rec / mx * 100:.2f}%;background:var(--text)" title="рекомендует игра {rec}"></span>'
        h += (f'<div class="hb w" title="Волна {w}: вал сильных {v}, минимум {mn or "нет"}, игра рекомендует {rec}"><span class="wl"><img src="{up}new/i/wave{w:02d}.png" alt="">{w}</span>'
              f'<span class="t"><i style="width:{v / mx * 100:.2f}%;background:{C_GOLD}"></i>{ticks}</span><b>{v:,}</b></div>'.replace(",", " "))
    return (f'<div class="pc chamfer"><h4>Вал к волне</h4><div class="key"><span><i style="background:{C_GOLD}"></i>вал сильных игроков</span>'
            f'<span><i class="tick" style="background:{C_RED}"></i>минимум, чтобы не течь</span><span><i class="tick" style="background:var(--text)"></i>рекомендует игра</span></div>{h}</div>')


def chart_breaks(head, rows, up):
    def cols(i, j, title):
        mx = max([share(r[k]) or 0 for r in rows for k in (i, j)]) or 1
        out = ""
        for r in rows:
            w = num(strip(r[0]))
            bars = ""
            for k, c, who in ((i, C_GOLD, "хай игры"), (j, C_BLUE, "общий поток")):
                v = share(r[k])
                bars += (f'<i style="--v:{max(2, v / mx * 100):.1f}%;height:{max(2, v / mx * 100):.1f}%;background:{c}" title="{who}: {strip(r[k])}"></i>' if v is not None
                         else f'<i class="na" title="{who}: {esc(strip(r[k]))}"></i>')
            out += f'<div class="col" title="Волна {w}: хай {esc(strip(r[i]))}, общий поток {esc(strip(r[j]))}"><span class="bx">{bars}</span><img src="{up}new/i/wave{w:02d}.png" alt=""><span>{w}</span></div>'
        return f'<h4>{title}, самый высокий столбец {round(mx * 100)}%</h4><div class="cols" role="img" aria-label="{title} по волнам">{out}</div>'
    return (f'<div class="pc chamfer"><div class="key"><span><i style="background:{C_GOLD}"></i>хай игры</span><span><i style="background:{C_BLUE}"></i>общий поток</span>'
            '<span><i style="background:repeating-linear-gradient(135deg,#33476b 0 3px,transparent 3px 6px)"></i>не измерить или мало данных</span></div>'
            + cols(1, 2, "Недобор золота") + cols(3, 4, "Игра кончается на этой волне") + "</div>")


def chart_range(head, rows, up):
    data = []
    for r in rows:
        w = num(strip(r[0])); med = num(strip(r[1])); lo, hi = [int(re.sub(r"\D", "", x)) for x in re.split(r"-", strip(r[2]))[:2]]
        data.append((w, med, lo, hi))
    mx = max(d[3] for d in data) * 1.03
    h = ""
    for w, med, lo, hi in data:
        h += (f'<div class="hb w" title="Волна {w}: медиана {med}, у половины игроков {lo} до {hi}"><span class="wl"><img src="{up}new/i/wave{w:02d}.png" alt="">{w}</span>'
              f'<span class="t"><i style="width:{med / mx * 100:.2f}%;background:{C_GOLD}"></i>'
              f'<span class="iqr" style="left:{lo / mx * 100:.2f}%;width:{(hi - lo) / mx * 100:.2f}%"></span></span><b>{med:,}</b></div>'.replace(",", " "))
    return (f'<div class="pc chamfer"><h4>Вал на волне, медиана</h4><div class="key"><span><i style="background:{C_GOLD}"></i>медиана</span>'
            '<span><i class="tick" style="width:14px;height:3px;background:var(--text)"></i>у половины игроков</span></div>' + h + '</div>')


def chart_endings(head, rows, up):
    data = [(num(strip(r[0])), num(strip(r[1]))) for r in rows]
    tot = sum(n for _, n in data) or 1; mx = max(n for _, n in data) or 1
    h = ""
    for w, n in data:
        h += (f'<div class="hb w" title="Волна {w}: {n} из {tot} игр"><span class="wl"><img src="{up}new/i/wave{w:02d}.png" alt="">{w}</span>'
              f'<span class="t"><i style="width:{n / mx * 100:.2f}%;background:{C_GOLD}"></i></span><b>{n}</b></div>')
    return f'<div class="pc chamfer"><h4>Сколько турнирных игр закончилось на каждой волне</h4>' + h + '</div>'


def chart_leaks(head, rows, up):
    data = [(num(strip(r[0])), share(r[1])) for r in rows]
    data = [(w, v) for w, v in data if w and v is not None]
    mx = max(v for _, v in data) or 1
    cols = ""
    for w, v in data:
        hot = v >= 0.3
        cols += (f'<div class="lkcol{" hot" if hot else ""}" title="Волна {w}: ликнули {round(v * 100)}% игроков">'
                 f'<b>{round(v * 100)}%</b><span class="lb"><i style="height:{max(3, v / mx * 100):.1f}%"></i></span>'
                 f'<img src="{up}new/i/wave{w:02d}.png" alt=""><span class="n">{w}</span></div>')
        if w == 10:
            cols += f'<div class="lkcol gate" title="Арена">{_SVG["swords"]}<span class="n">арена</span></div>'
    return ('<div class="pc chamfer"><h4>Сколько игроков ликнули на каждой волне</h4><div class="lkwrap"><div class="lkr">' + cols + '</div></div>'
            f'<div class="key"><span><i style="background:{C_RED}"></i>треть игроков и больше</span><span><i style="background:var(--gold-dim)"></i>меньше трети</span></div></div>')


CHARTS = {  # (markdown file, id of the heading the table sits under) -> builder; the table moves under a "Таблица" toggle
    ("reference.md", "главное-сколько-вала"): lambda h, r, up: chart_value_bins(h, r),
    ("reference.md", "сколько-золота-приходит"): chart_gold,
    ("reference.md", "вал-по-волнам"): chart_value,
    ("reference.md", "где-ломаются"): chart_breaks,
    ("research.md", "вал-по-волнам"): chart_range,
    ("tournament.md", "как-заканчивались-игры"): chart_endings,
    ("tournament.md", "где-ликают-на-турнирах"): chart_leaks,
}


_SVG = {
    "bolt": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M9.5 1 3 9h4l-1 6 6.5-8h-4z" fill="#d7ab55"/></svg>',
    "check": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 8.5 5.5 12 9 5" fill="none" stroke="#4fb575" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="m10 9 4 4m0-4-4 4" stroke="#e0594d" stroke-width="2" stroke-linecap="round"/></svg>',
    "bars": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 14h12" stroke="#8c7342" stroke-width="1.4"/><rect x="3" y="8" width="2.6" height="5" fill="#d7ab55"/><rect x="6.7" y="5" width="2.6" height="8" fill="#d7ab55"/><rect x="10.4" y="2" width="2.6" height="11" fill="#d7ab55"/></svg>',
    "info": '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.4" fill="none" stroke="#d7ab55" stroke-width="1.4"/><path d="M8 7v4.5" stroke="#ece4d2" stroke-width="1.8" stroke-linecap="round"/><circle cx="8" cy="4.6" r="1.1" fill="#ece4d2"/></svg>',
    "book": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 3.2c2.2-.8 4.2-.6 6 .8 1.8-1.4 3.8-1.6 6-.8V13c-2.2-.8-4.2-.6-6 .8-1.8-1.4-3.8-1.6-6-.8z" fill="none" stroke="#d7ab55" stroke-width="1.3" stroke-linejoin="round"/><path d="M8 4v9.6" stroke="#d7ab55" stroke-width="1.1"/></svg>',
    "ask": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5.6 5.6a2.5 2.5 0 1 1 3.4 2.3c-.7.3-1 .8-1 1.5v.6" fill="none" stroke="#d7ab55" stroke-width="1.8" stroke-linecap="round"/><circle cx="8" cy="12.8" r="1.1" fill="#d7ab55"/></svg>',
    "star": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m8 1.6 1.9 4.1 4.5.5-3.4 3 1 4.4L8 11.4l-4 2.2 1-4.4-3.4-3 4.5-.5z" fill="#d7ab55"/></svg>',
    "swords": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4l2.6.5 9 9-2.1 2.1-9-9z" fill="#ece4d2"/><path d="M20 4l-2.6.5-9 9 2.1 2.1 9-9z" fill="#ece4d2"/><path d="M15.6 15.6l3 3M8.4 15.6l-3 3" stroke="#d7ab55" stroke-width="2.4" stroke-linecap="round"/></svg>',
    "play": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5v11l9-5.5z" fill="#e0594d"/></svg>',
    "chat": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 3h11v7.5H7l-3 2.5v-2.5H2.5z" fill="none" stroke="#d7ab55" stroke-width="1.4" stroke-linejoin="round"/><path d="M5 6.7h6" stroke="#ece4d2" stroke-width="1.4" stroke-linecap="round"/></svg>',
    "warn": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.8 15 14H1z" fill="#e0594d"/><path d="M8 6v4" stroke="#152036" stroke-width="1.8" stroke-linecap="round"/><circle cx="8" cy="12" r="1" fill="#152036"/></svg>',
    "playg": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5v11l9-5.5z" fill="currentColor"/></svg>',
}
# section button icons by words in the heading, first match wins; unknown headings get no icon
TOC_ICONS = [
    ("медали", "svg:star"), ("заканчивались", "new/i/wave17.png"), ("где ликают", "new/i/wave08.png"), ("надёжные деферы", "icons/role_wall.png"),
    ("корм:", "new/i/wisp.png"), ("яркие", "svg:bolt"), ("комментатор", "svg:chat"), ("откуда данные", "svg:info"),
    ("корм и деф", "new/i/wisp.png"), ("что сказать", "new/i/wave07.png"), ("пять решений", "new/i/champ.png"), ("фразы", "svg:chat"),
    ("пик своей", "icons/BTNstromgardefootman.png"), ("что проверять", "svg:info"), ("арена", "svg:swords"), ("кинга", "new/i/king.png"), ("экономика", "new/i/wisp.png"),
    ("за соперником", "svg:ask"), ("примеры с турниров", "svg:playg"),
    ("главное", "svg:bolt"), ("как читать", "svg:info"), ("словарь", "svg:book"), ("неизвестно", "svg:ask"),
    ("миф", "svg:check"), ("общий поток", "svg:swords"), ("вал по волнам", "svg:bars"),
    ("первая волна", "new/i/wave01.png"), ("маршрут", "new/i/wave05.png"), ("волны 10", "new/i/wave16.png"),
    ("опасные", "new/i/wave17.png"), ("ломаются", "new/i/wave17.png"),
    ("держать", "new/i/merc_ballista.png"), ("засыл", "new/i/merc_behemoth.png"),
    ("виспы", "new/i/wisp.png"), ("ламб", "new/i/lumberup.png"),
    ("чемп", "new/i/champ.png"), ("король", "new/i/king.png"), ("геро", "svg:star"),
    ("лики", "new/i/gold.png"), ("золот", "new/i/gold.png"),
    ("ролл", "icons/BTNSummonWaterElemental.png"), ("тир", "icons/BTNSummonWaterElemental.png"),
]


HEAD_ICONS = [("Самые надёжные деферы", "icons/role_wall.png"), ("Корм: кто быстрее", "new/i/wisp.png")]


def toc_link(i, t, up):
    label = re.sub("<[^>]+>", "", t); k = label.lower()
    ico = next((v for w, v in TOC_ICONS if w in k), None)
    if not ico:
        return f'<a class="noi" href="#{i}">{label}</a>'
    inner = _SVG[ico[4:]] if ico.startswith("svg:") else f'<img src="{up}{ico}" alt="">'
    return f'<a href="#{i}"><span class="ti">{inner}</span>{label}</a>'


def tournament_cards(body, up):
    """lists on the tournament page become cards: quotes with a timestamp button, videos, short facts"""
    ts = re.compile(r'\s*<a href="(https://youtu\.be/[^"]+[?&]t=\d+)">([^<]+)</a>\s*\.?\s*$', re.S)
    vid = re.compile(r'^\s*<a href="(https://youtu\.be/[^"?]+)">([^<]+)</a>\s*:?\s*(.*)$', re.S)

    def ul(m):
        items = re.findall(r"<li>(.*?)</li>", m.group(1), re.S)
        if not items or "<ul" in m.group(1):
            return m.group(0)
        if all(ts.search(x) for x in items):
            cards = ""
            for x in items:
                t = ts.search(x); text = x[:t.start()].strip()
                cards += (f'<figure class="qc chamfer"><span class="qm" aria-hidden="true">“</span><p>{text}</p>'
                          f'<a class="tbtn" href="{t.group(1)}" title="Открыть запись на этой секунде">{_SVG["playg"]}{t.group(2)}</a></figure>')
            return f'<div class="quotes">{cards}</div>'
        if all(vid.match(x) for x in items):
            cards = ""
            for x in items:
                v = vid.match(x); about = v.group(3).strip()
                cards += (f'<a class="vid chamfer" href="{v.group(1)}"><span class="pl">{_SVG["play"]}</span>'
                          f'<span><b>{about[:1].upper() + about[1:] if about else v.group(2)}</b><span>{v.group(2)}</span></span></a>')
            return f'<div class="vids">{cards}</div>'
        return f'<ul class="facts">{m.group(1)}</ul>'
    body = re.sub(r"<ul>(.*?)</ul>", ul, body, flags=re.S)
    # creep icon next to a wave number in running text
    rx = re.compile(r"(?<![\d/.,:])(20|1\d|[1-9])-(я|ю|й|ой|ую)(?=(?:(?:,| и) (?:20|1\d|[1-9])-(?:я|ю|й|ой|ую))* волн)")
    return text_sub(body, rx, lambda m: f'<span class="nw"><img class="wvi" src="{up}new/i/wave{int(m.group(1)):02d}.png" alt="">{m.group(0)}</span>')


CAP_BADGE = {  # decision type -> icon (path under the site root or svg key), short label, css class
    "champ_yes": ("new/i/champ.png", "чемп берём", "ok"), "champ_no": ("new/i/champ.png", "чемп пропускаем", "no"),
    "champ_mid": ("new/i/champ.png", "чемп по ситуации", "mid"), "send": ("new/i/merc_ballista.png", "окно засыла", "send"),
    "save": ("new/i/lumber.png", "копим ламб", ""), "value": ("new/i/gold.png", "вал", ""), "gold": ("new/i/gold.png", "золото", ""),
    "eco": ("new/i/wisp.png", "эко", ""), "pick": ("icons/role_dps.png", "пик", ""), "debuff": ("icons/role_debuff.png", "дебаф", ""),
    "pierce": ("icons/atk_pierce.png", "пирс", ""), "arena": ("svg:swords", "арена", ""), "warn": ("svg:warn", "осторожно", "warn"),
    "info": ("svg:info", "мало данных", ""),
}
CAP_LINK = {"champ": ("Чемп", "чемп"), "send": ("Засылать или копить", "засылать-или-копить"), "eco": ("Вал или эко", "вал-или-эко"),
            "arena": ("Арена", "арена"), "king": ("Кинг", "кинг"), "pick": ("Пик своей команды", "пик-своей-команды"), "enemy": ("За соперником", "за-соперником")}
CAP_ATK = {"колющая": "atk_pierce", "обычная": "atk_normal", "магическая": "atk_magic", "осадная": "atk_siege", "хаос": "atk_chaos"}
CAP_ARM = {"без брони": "arm_none", "лёгкая": "arm_light", "средняя": "arm_medium", "тяжёлая": "arm_heavy", "укреплённая": "arm_fort"}
CAP_CSS = """
.crail-wrap{overflow-x:auto;scroll-snap-type:x proximity;margin:0 -4px;padding:4px 4px 10px;scrollbar-width:thin}
.crail{display:flex;gap:3px;min-width:max-content}
.crail button{all:unset;cursor:pointer;scroll-snap-align:start;display:flex;flex-direction:column;align-items:center;gap:4px;padding:6px 1px 5px;border-radius:3px;min-width:44px}
@media (min-width:821px){.crail{min-width:0}.crail button{flex:1 1 0;min-width:28px}.crail .wi{width:100%;max-width:36px;height:auto;aspect-ratio:1}}
.crail button:hover,.crail button:focus-visible{background:var(--raised)}
.crail button:focus-visible{outline:2px solid var(--gold);outline-offset:1px}
.crail button[aria-pressed="true"]{background:var(--raised);box-shadow:inset 0 0 0 1px var(--gold)}
.crail .wi{width:36px;height:36px;border-radius:2px;box-shadow:0 0 0 1px var(--gold-dim)}
.crail .n{font-family:Philosopher,serif;font-weight:700;font-size:16px;line-height:1;color:var(--text)}
.crail button[aria-pressed="true"] .n{color:var(--gold)}
.crail .bd{display:flex;gap:2px;height:13px}
.crail .bd .cbg,.crail .bd .cbg img,.crail .bd .cbg svg{width:13px;height:13px}
.crail .bd .cbg.no::after{top:5px}
.crail .gate{justify-content:flex-end}
.crail .gate>svg{width:32px;height:32px;padding:3px;border-radius:50%;background:var(--panel);box-shadow:0 0 0 1px var(--gold)}
.crail .gate .n{font-size:12.5px;color:var(--gold)}
.cbg{position:relative;display:inline-flex;width:16px;height:16px;flex:none}
.cbg img,.cbg svg{width:16px;height:16px;border-radius:2px}
.cbg.no::after{content:"";position:absolute;left:-1px;right:-1px;top:7px;height:2px;background:var(--red);transform:rotate(-40deg)}
.cbg.mid{opacity:.5}
.cbg.ok img{box-shadow:0 0 0 1px var(--green)}
.cbg.send img{box-shadow:0 0 0 1px var(--red)}
.ccard{--cut:10px;background:var(--panel);box-shadow:inset 0 0 0 1px var(--line);padding:16px 18px;margin-top:6px}
.ccard .hd{display:grid;grid-template-columns:46px 1fr;align-items:center;gap:12px;margin-bottom:10px}
.ccard .hd>div{min-width:0}
.ccard .hd>img,.ccard .hd>svg{width:46px;height:46px;border-radius:2px;box-shadow:0 0 0 1px var(--gold-dim)}
.ccard .hd>svg{border-radius:50%;padding:4px;background:var(--night)}
.ccard h3{margin:0;font-size:22px}
.ccard .chips{display:flex;flex-wrap:wrap;gap:6px}
.ccard .chip{display:inline-flex;align-items:center;gap:5px;font-size:13.5px;padding:2px 9px;border-radius:3px;background:var(--raised);color:var(--text-2)}
.ccard .chip img{width:18px;height:18px;border-radius:2px}
.ccard ul.calls{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.ccard ul.calls li{display:grid;grid-template-columns:22px 1fr;gap:10px;align-items:start;font-size:16px;line-height:1.45}
.ccard ul.calls .cbg,.ccard ul.calls .cbg img,.ccard ul.calls .cbg svg{width:22px;height:22px}
.ccard ul.calls .cbg.no::after{top:10px}
.ccard .units{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-top:12px;padding-top:10px;border-top:1px solid var(--line);font-size:14px;color:var(--text-2)}
.ccard .units span{display:inline-flex;align-items:center;gap:5px;color:var(--text)}
.ccard .units img{width:22px;height:22px;border-radius:2px;box-shadow:0 0 0 1px var(--gold-dim)}
.ccard .more{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.ccard .more a{font-size:13.5px;padding:3px 10px;border-radius:3px;background:var(--raised);color:var(--gold);text-decoration:none;box-shadow:inset 0 0 0 1px var(--line)}
.ccard .more a:hover,.ccard .more a:focus-visible{box-shadow:inset 0 0 0 1px var(--gold)}
.ckey{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--text-2);margin-top:4px}
.ckey span{display:inline-flex;align-items:center;gap:5px}
@media (max-width:600px){.ccard{padding:14px 12px}.ccard ul.calls li{font-size:15px}.ccard .hd{grid-template-columns:40px 1fr;gap:10px}.ccard .hd>img,.ccard .hd>svg{width:40px;height:40px}.ccard h3{font-size:19px}}
"""


def captain_rail(up):
    """wave rail with decision badges and a card per wave for the Руль page"""
    import json as _json
    tools = Path(__file__).resolve().parent
    C = _json.loads((tools / "captain_waves.json").read_text(encoding="utf-8"))
    D = _json.loads((tools / "concept_data.json").read_text(encoding="utf-8"))
    W = {str(w["w"]): w for w in D["waves"]}

    def bg(t, big=False):
        ico, lab, cls = CAP_BADGE[t]
        inner = _SVG[ico[4:]] if ico.startswith("svg:") else f'<img src="{up}{ico}" alt="">'
        return f'<span class="cbg {cls}" title="{lab}">{inner}</span>'

    order = [str(i) for i in range(1, 11)] + ["a"] + [str(i) for i in range(11, 21)]
    rail, cards = "", ""
    for k in order:
        calls = C["waves"].get(k, [])
        types = []
        for t, _, _ in calls:
            if t not in types: types.append(t)
        badges = "".join(bg(t) for t in types[:3])
        if k == "a":
            rail += f'<button class="gate" data-w="a" aria-pressed="false" aria-label="Арена">{_SVG["swords"]}<span class="n">арена</span><span class="bd">{badges}</span></button>'
            head = f'{_SVG["swords"]}<div><h3>Арена после 10-й</h3><div class="chips"><span class="chip">армии команд дерутся друг с другом, засыл идёт в этот бой</span></div></div>'
        else:
            w = W.get(k, {})
            rail += f'<button data-w="{k}" aria-pressed="false" aria-label="Волна {k}"><img class="wi" src="{up}new/i/wave{int(k):02d}.png" alt=""><span class="n">{k}</span><span class="bd">{badges}</span></button>'
            chips = ""
            if w.get("atk"): chips += f'<span class="chip"><img src="{up}icons/{CAP_ATK.get(w["atk"], "atk_normal")}.png" alt="">атака {esc(w["atk"])}</span>'
            if w.get("arm"): chips += f'<span class="chip"><img src="{up}icons/{CAP_ARM.get(w["arm"], "arm_none")}.png" alt="">броня {esc(w["arm"])}</span>'
            rec = C["rec"].get(k)
            if rec: chips += f'<span class="chip"><img src="{up}new/i/gold.png" alt="">рекомендованный вал {rec:,}</span>'.replace(",", " ")
            head = f'<img src="{up}new/i/wave{int(k):02d}.png" alt=""><div><h3>Волна {k}: {esc(w.get("creep", ""))}</h3><div class="chips">{chips}</div></div>'
        items = "".join(f'<li>{bg(t)}<span>{esc(txt)}</span></li>' for t, txt, _ in calls)
        units = ""
        u = (W.get(k) or {}).get("units") or {}
        if u.get("mode") == "hold" and u.get("good"):
            g = u["good"][:3]
            units = '<div class="units">Держат лучше:' + "".join(f'<span><img src="{up}icons/{esc(x["icon"])}" alt="">{esc(x["name"])}</span>' for x in g) + f'<span style="color:var(--text-2)">с {esc(g[0]["name"])} текут {round(g[0]["leak"] * 100)}% против {round(u["avg"] * 100)}%</span></div>'
        elif u.get("mode") == "pick" and u.get("top"):
            units = '<div class="units">Чаще всего стоят:' + "".join(f'<span><img src="{up}icons/{esc(x["icon"])}" alt="">{esc(x["name"])}</span>' for x in u["top"][:4]) + '</div>'
        links = []
        for _, _, l in calls:
            if l not in links: links.append(l)
        more = '<div class="more">' + "".join(f'<a href="#{CAP_LINK[l][1]}">{CAP_LINK[l][0]}</a>' for l in links) + '</div>'
        cards += f'<div class="ccard chamfer" data-w="{k}"{"" if k == "1" else " hidden"}><div class="hd">{head}</div><ul class="calls">{items}</ul>{units}{more}</div>'
    key = "".join(f'<span>{bg(t)}{CAP_BADGE[t][1]}</span>' for t in ("champ_yes", "champ_no", "send", "save", "value", "eco", "debuff", "warn"))
    js = """<script>(()=>{const r=document.querySelector('.crail'),cs=[...document.querySelectorAll('.ccard[data-w]')];
const seq=[...r.querySelectorAll('button')].map(b=>b.dataset.w);
function show(w,focus){if(!seq.includes(w))w='1';r.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.w===w));
cs.forEach(c=>c.hidden=c.dataset.w!==w);const b=r.querySelector('button[data-w="'+w+'"]');if(focus)b.focus();
const wr=r.parentElement;if(wr.scrollWidth>wr.clientWidth)wr.scrollTo({left:Math.max(0,b.offsetLeft-wr.clientWidth/2+b.offsetWidth/2),behavior:'smooth'});
try{history.replaceState(null,'','#w='+w)}catch(_){}}
r.addEventListener('click',e=>{const b=e.target.closest('button');if(b)show(b.dataset.w)});
r.addEventListener('keydown',e=>{if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft')return;const b=e.target.closest('button');if(!b)return;
const i=seq.indexOf(b.dataset.w);show(seq[Math.max(0,Math.min(seq.length-1,i+(e.key==='ArrowRight'?1:-1)))],true);e.preventDefault()});
let w='1';try{const m=location.hash.match(/w=(\\d+|a)/);if(m)w=m[1]}catch(_){}show(w)})();</script>"""
    return (f'<style>{CAP_CSS}</style><div class="crail-wrap"><div class="crail" role="group" aria-label="Волны 1 до 20 и арена">{rail}</div></div>'
            f'<div class="ckey">{key}</div>{cards}{js}')


def render(src, depth):
    text = (ROOT / src).read_text(encoding="utf-8")
    text = re.sub(r"^\*\*\[(?:Шпаргалка|Основы)\].*\*\*\s*\n", "", text, flags=re.M)  # the markdown nav line is replaced by the page nav
    md = markdown.Markdown(extensions=["tables", "toc", "sane_lists", "md_in_html"], extension_configs={"toc": {"slugify": markdown.extensions.toc.slugify_unicode}})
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
    body = body.replace('src="UP/', f'src="{up}')
    if src == "captain.md":
        body = body.replace('<div id="captain-rail"></div>', captain_rail(up))
        hico = {"Чемп": "new/i/champ.png", "Засылать или копить": "new/i/merc_ballista.png", "Вал или эко": "new/i/wisp.png", "Кинг": "new/i/king.png"}
        body = re.sub(r'(<h3 id="[^"]+">)(Чемп|Засылать или копить|Вал или эко|Арена|Кинг)(</h3>)',
                      lambda m: m.group(1) + (f'<span class="hi">{_SVG["swords"]}</span>' if m.group(2) == "Арена" else f'<img class="hi" src="{up}{hico[m.group(2)]}" alt="">') + m.group(2) + m.group(3), body)
    body = re.sub(r"<th([^>]*)>([^<]+)</th>", lambda m: f"<th{m.group(1)}>{term_icons(m.group(2), up)}</th>" if html.unescape(m.group(2)).strip().lower() in TERM else m.group(0), body)
    body = re.sub(r"(<h3[^>]*>)(Стенка|Настрел|Аура и поддержка|Ауры и поддержка|Дебаферы)(</h3>)", lambda m: m.group(1) + term_icons(m.group(2), up) + m.group(3), body)

    # footer: the closing lines of every markdown file
    foot = []
    for pat in (r"<p>Есть предложения.*?</p>\s*", r"<p>Иконки юнитов взяты.*?</p>\s*"):
        m = re.search(pat, body, re.S)
        if m:
            foot.append(m.group(0).strip()); body = body.replace(m.group(0), "")
    if not any("Telegram" in f for f in foot): foot.insert(0, f"<p>{TELEGRAM}</p>")

    # charts and table enhancements, by the heading each table sits under
    out, pos, last = "", 0, None
    for m in re.finditer(r'<h[23] id="([^"]+)">|<table>.*?</table>|<p><img [^>]*champion\.svg"[^>]*></p>', body, re.S):
        out += body[pos:m.start()]; pos = m.end(); g = m.group(0)
        if g.startswith("<h"):
            last = m.group(1); out += g; continue
        if "champion.svg" in g:
            out += chart_champion(up); continue
        builder = CHARTS.get((src, last))
        enhanced = enhance_table(g, up)
        if builder:
            head, rows = parse_table(g)
            out += builder(head, rows, up) + f'<details class="raw"><summary>Таблица</summary>{enhanced}</details>'
        else:
            out += enhanced
    body = out + body[pos:]
    body = text_sub(body, re.compile(r"(?<![\d/])(10)/(\d{1,2})(?![\d/%])"),
                    lambda m: f'<span class="nw" title="{m.group(1)} виспов, {m.group(2)} апов ламбера"><img class="ei" src="{up}new/i/wisp.png" alt="">{m.group(1)}/<img class="ei" src="{up}new/i/lumberup.png" alt="">{m.group(2)}</span>')

    if src == "tournament.md":
        body = tournament_cards(body, up)
    body = res_icons(body, up)
    # wisp/lumber-up pairs like 3/1 or 6/1 where the element talks about the economy (10/N is handled above)
    eco_pair = re.compile(r"(?<![\d/.,])([1-9])/([0-9])(?![\d/%])")
    body = re.sub(r"(<(td|li|p)\b[^>]*>)(.*?)(</\2>)",
                  lambda m: m.group(1) + (text_sub(m.group(3), eco_pair, lambda x: f'<span class="nw" title="{x.group(1)} виспов, {x.group(2)} апов ламбера"><img class="ei" src="{up}new/i/wisp.png" alt="">{x.group(1)}/<img class="ei" src="{up}new/i/lumberup.png" alt="">{x.group(2)}</span>')
                                      if re.search(r"висп|[Ээ]ко|табло", strip(m.group(3))) else m.group(3)) + m.group(4), body, flags=re.S)

    # hero, contents and sections
    title = re.sub("<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", body).group(1))
    first = body.find("<h2")
    hero, rest = (body[:first], body[first:]) if first >= 0 else (body, "")
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', rest)
    toc = ('<nav class="toc" aria-label="Содержание">' + "".join(toc_link(i, t, up) for i, t in heads) + "</nav>") if len(heads) >= 5 else ""
    for hk, hi in HEAD_ICONS:
        rest = re.sub(r'(<h2 id="[^"]+">)(?=[^<]*' + hk + ')', lambda m: m.group(1) + f'<img class="hi" src="{up}{hi}" alt="">', rest, flags=re.I)
    parts = re.split(r'(?=<h2 id=")', rest)
    secs = ""
    for p in parts:
        if p.strip():
            sid = re.match(r'<h2 id="([^"]+)"', p).group(1)
            secs += f'<section aria-labelledby="{sid}">{p}</section>'
    body = f'<header class="hero">{hero}</header>\n{toc}\n{secs}\n{STACK_JS}'
    return title, body, "\n".join(foot)


def page(key, src, depth):
    t, body, foot = render(src, depth)
    up = "../" * depth
    body = re.sub(r"<th([^>]*)>([^<]+)</th>", lambda m: f"<th{m.group(1)}>{term_icons(m.group(2), up)}</th>" if html.unescape(m.group(2)).strip().lower() in TERM else m.group(0), body)
    body = re.sub(r"(<(p|li)>)(.*?)(</\2>)", lambda m: m.group(1) + prose_terms(m.group(3), up) + m.group(4), body, flags=re.S)
    out = PAGE.format(title=html.escape(t), night_css=NIGHT_CSS, prose_css=PROSE_CSS, nav=nav(key, depth), body=body, footer=foot)
    # a space inside a number such as 25 000 must not break a line
    return re.sub(r"(?<=[\s>'(])(\d{1,3}) (\d{3})(?=[\s<.,:;)'])", "\\1\u00a0\\2", out)


def cheatsheet(depth):
    """docs/new/index.html on top, README.md below it, one footer"""
    tools = Path(__file__).resolve().parent  # the interactive part: concept template + data kept next to this script
    s = (tools / "concept_template.html").read_text(encoding="utf-8").replace("__DATA__", (tools / "concept_data.json").read_text(encoding="utf-8"))
    t, body, foot = render("README.md", depth)
    body = body.replace('<header class="hero">', '<div class="intro">', 1).replace("</header>", "</div>", 1)
    body = re.sub(r"<h1([^>]*)>(.*?)</h1>", r"<h2\1>\2</h2>", body, count=1, flags=re.S)
    up = "../" * depth
    s = s.replace("const W=D.waves, U='../icons/', I='i/';", f"const W=D.waves, U='{up}icons/', I='{up}new/i/';")
    s = s.replace("</style>", NAVX + PROSE_CSS + ".prose .intro h2{margin-bottom:8px}\n.prose .intro p{color:var(--text-2);max-width:66ch}\n</style>", 1)
    s = re.sub(r'<nav class="sitenav".*?</nav>', nav("cheat", depth), s, count=1, flags=re.S)
    s = s.replace("<footer>", f'<div class="prose">\n{body}\n</div>\n\n<footer>', 1)
    s = s.replace("</style>", ".who .big.arena-ic{align-self:start;aspect-ratio:1/1;height:auto}\n</style>", 1)
    # a space inside a number such as 8 000 must not break a line
    s = re.sub(r"(?<=[\s>'(])(\d{1,3}) (\d{3})(?=[\s<.,:;)'])", "\\1\u00a0\\2", s)
    return s


def nav(cur, depth):
    up = "../" * depth
    out = '<nav class="sitenav" aria-label="Разделы гайда">'
    for key, title, folder, _ in PAGES:
        href = up + (folder + "/" if folder else "") or "./"
        out += f'<a href="{href}"' + (' aria-current="page"' if key == cur else "") + f'><svg viewBox="0 0 24 24" aria-hidden="true">{NAV_ICONS[key]}</svg>{title}</a>'
    js = "<script>(function(){var n=document.currentScript.parentNode,a=n.querySelector('[aria-current]');if(a)n.scrollLeft=a.offsetLeft-(n.clientWidth-a.offsetWidth)/2;})()</script>"
    return out + js + "</nav>"


def patch_nav(path, cur, depth):
    s = path.read_text(encoding="utf-8")
    s = re.sub(r"/\*nav2\*/.*?/\*end nav2\*/\n?", "", s, flags=re.S)
    s = s.replace("</style>", (NAVX if "sitenav{" in s else NAV_CSS) + "</style>", 1)
    if '<nav class="sitenav"' in s:
        s = re.sub(r'<nav class="sitenav".*?</nav>', nav(cur, depth), s, count=1, flags=re.S)
    else:
        s = s.replace("<main>\n", "<main>\n" + nav(cur, depth) + "\n", 1)
    path.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    (DOCS / "assets").mkdir(exist_ok=True)
    for f in (ROOT / "assets").glob("*"):
        if f.is_dir(): shutil.copytree(f, DOCS / "assets" / f.name, dirs_exist_ok=True)
        else: shutil.copy(f, DOCS / "assets" / f.name)
    for key, title, folder, src in PAGES:
        if not src:
            continue
        d = DOCS / folder if folder else DOCS; d.mkdir(exist_ok=True)
        depth = 1 if folder else 0
        out = cheatsheet(depth) if key == "cheat" else page(key, src, depth)
        (d / "index.html").write_text(out, encoding="utf-8")
        print("page", folder, len(out))
    if "--no-nav" not in sys.argv:  # the stats page and the builds viewer only get their nav row refreshed
        patch_nav(DOCS / "stats" / "index.html", "stats", 1)
        (DOCS / "new").mkdir(exist_ok=True)  # the old concept address forwards to the site root too
        (DOCS / "new" / "index.html").write_text('<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Основы</title><meta http-equiv="refresh" content="0; url=../"><link rel="canonical" href="../"></head><body><a href="../">Основы</a></body></html>', encoding="utf-8")
        (DOCS / "cheatsheet").mkdir(exist_ok=True)  # old address of Основы: forward to the site root
        (DOCS / "cheatsheet" / "index.html").write_text('<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Основы</title><meta http-equiv="refresh" content="0; url=../"><link rel="canonical" href="../"></head><body><a href="../">Основы</a></body></html>', encoding="utf-8")
        patch_nav(DOCS / "builds" / "index.html", "builds", 1)
        if (DOCS / "rating" / "index.html").exists():  # the rating page is written by scripts/rating_page.py
            patch_nav(DOCS / "rating" / "index.html", "rating", 1)
        print("nav patched")
