"""Build the static website in docs/ from the saved summaries. No network, no Claude."""
import datetime as dt
import html
from pathlib import Path

E = html.escape
LABEL = {"Yes": "Relevant", "Partly": "Partly relevant", "No": "Not relevant"}
LEVEL = {"Yes": 3, "Partly": 2, "No": 1}

FONTS = ('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=Source+Sans+3:wght@400;600;700&family=Source+Serif+4:opsz,wght@8..60,600&display=swap">')

# Colors follow H&E staining: hematoxylin (violet) and eosin (pink).
CSS = """
:root{--bg:#f7f7fb;--surface:#fff;--ink:#1d1a33;--muted:#62607a;--line:#dddbea;
--hema:#44358c;--eosin:#b83b72;--tint:#fbeaf2;color-scheme:light;
--serif:'Source Serif 4',Georgia,serif;--sans:'Source Sans 3',system-ui,sans-serif}
@media(prefers-color-scheme:dark){:root{--bg:#14121f;--surface:#1d1a2c;--ink:#eceaf6;
--muted:#a5a2bd;--line:#332f49;--hema:#a898f0;--eosin:#f07fb0;--tint:#33202e;color-scheme:dark}}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 var(--sans)}
main{max-width:62rem;margin:0 auto;padding:2rem 1rem 4rem}
h1,h2,h3{font-family:var(--serif);line-height:1.25;text-wrap:balance}
h1{font-size:2rem;margin:0}h2{font-size:1.2rem;margin:2rem 0 .5rem}
a{color:var(--hema)}
:focus-visible{outline:3px solid var(--eosin);outline-offset:2px}
.muted{color:var(--muted)}
.tools{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:1.5rem 0 .5rem}
.tools button,.btn{font:600 .95rem var(--sans);padding:.4rem .85rem;border-radius:2rem;
border:1px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer}
.tools button[aria-pressed=true],.btn[aria-pressed=true]{background:var(--hema);border-color:var(--hema);color:var(--bg)}
#q{font:inherit;flex:1 1 14rem;padding:.45rem .9rem;border-radius:2rem;border:1px solid var(--line);
background:var(--surface);color:var(--ink)}
.day{font-size:1rem;color:var(--muted);margin:1.8rem 0 .5rem}
.row{display:grid;grid-template-columns:1fr 11rem;gap:1.2rem;background:var(--surface);
border:1px solid var(--line);border-left:5px solid var(--line);border-radius:.4rem;
padding:1rem 1.2rem;margin-bottom:.7rem;position:relative}
.row:hover{border-color:var(--hema)}
.row.Yes{border-left-color:var(--eosin)}.row.Partly{border-left-color:var(--hema)}
.row h3{margin:.3rem 0;font-size:1.2rem}
.row h3 a{color:var(--ink);text-decoration:none}
.row h3 a::after{content:"";position:absolute;inset:0}
.row p{margin:.3rem 0}
.row img{width:100%;height:8rem;object-fit:cover;object-position:left top;border-radius:.3rem;background:#fff}
.row.read{opacity:.55}
.meta{display:flex;flex-wrap:wrap;gap:.3rem 1rem;align-items:center;font-size:.9rem;color:var(--muted)}
.rel{display:inline-flex;gap:.4rem;align-items:center;font-weight:700;color:var(--ink)}
.rel i{width:.5rem;height:.9rem;border-radius:1px;background:var(--line)}
.rel i+i{margin-left:-.25rem}
.rel i.on{background:var(--hema)}.Yes .rel i.on,.rel.Yes i.on{background:var(--eosin)}
.mark{position:relative;z-index:1;margin-left:auto;cursor:pointer;display:flex;gap:.35rem;align-items:center}
article{max-width:46rem}
.use{background:var(--tint);border-radius:.4rem;padding:.2rem 1.2rem 1rem;margin:1.5rem 0}
.use h2{margin-top:1rem}
.note{border:1px solid var(--eosin);border-radius:.4rem;padding:.6rem 1rem}
li{margin-bottom:.4rem}
figure{margin:1.5rem 0;width:min(62rem,calc(100vw - 2rem))}
figure button{padding:0;border:1px solid var(--line);border-radius:.4rem;background:#fff;cursor:zoom-in;
display:block;width:100%;max-width:46rem;overflow:hidden}
figure img{display:block;width:100%}
figcaption{max-width:46rem;margin-top:.4rem;color:var(--muted)}
dialog{border:0;padding:0;max-width:96vw;max-height:94vh;overflow:auto;background:#fff;cursor:zoom-out}
dialog::backdrop{background:#000c}
dialog img{display:block;width:max(100%,900px)}
@media(max-width:640px){.row{grid-template-columns:1fr}.row img{height:7rem}h1{font-size:1.6rem}}
"""

INDEX_JS = """
const rows=[...document.querySelectorAll('.row')],q=document.getElementById('q'),
 tabs=[...document.querySelectorAll('[data-filter]')],unread=document.getElementById('unread');
let rel='';
const get=k=>{try{return localStorage.getItem('read-'+k)==='1'}catch(e){return false}},
 set=(k,v)=>{try{localStorage.setItem('read-'+k,v?'1':'0')}catch(e){}};
function filter(){
 rows.forEach(r=>r.hidden=!(r.textContent.toLowerCase().includes(q.value.toLowerCase())
  &&(!rel||r.dataset.rel===rel)&&!(unread.getAttribute('aria-pressed')==='true'&&r.classList.contains('read'))));
 document.querySelectorAll('section').forEach(s=>s.hidden=!s.querySelector('.row:not([hidden])'));
 document.getElementById('empty').hidden=rows.some(r=>!r.hidden)}
function sync(){rows.forEach(r=>{const v=get(r.dataset.key);r.querySelector('input').checked=v;r.classList.toggle('read',v)});filter()}
q.oninput=filter;
tabs.forEach(b=>b.onclick=()=>{rel=b.dataset.filter;tabs.forEach(t=>t.setAttribute('aria-pressed',t===b));filter()});
unread.onclick=()=>{unread.setAttribute('aria-pressed',unread.getAttribute('aria-pressed')!=='true');filter()};
rows.forEach(r=>r.querySelector('input').onchange=e=>{set(r.dataset.key,e.target.checked);sync()});
addEventListener('storage',sync);addEventListener('pageshow',sync);sync();
"""

PAPER_JS = """
const b=document.getElementById('mark'),k='read-'+b.dataset.key;
const show=v=>{b.setAttribute('aria-pressed',v);b.textContent=v?'Marked as read':'Mark as read'};
let v=false;try{v=localStorage.getItem(k)==='1'}catch(e){}show(v);
b.onclick=()=>{v=!v;try{localStorage.setItem(k,v?'1':'0')}catch(e){}show(v)};
const d=document.querySelector('dialog'),big=d.querySelector('img');
document.querySelectorAll('figure button').forEach(f=>f.onclick=()=>{const i=f.querySelector('img');
big.src=i.src;big.alt=i.alt;d.showModal()});
d.onclick=()=>d.close();
"""


def page(title, body, root=""):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{E(title)}</title>'
            f'{FONTS}<link rel="stylesheet" href="{root}style.css"></head>'
            f"<body><main>{body}</main></body></html>")


def day(iso):
    try:
        d = dt.date.fromisoformat(iso)
        return f"{d:%A} {d.day} {d:%B %Y}"
    except ValueError:
        return iso


def meter(rel):
    bars = "".join(f'<i class="{"on" if n <= LEVEL[rel] else ""}"></i>' for n in (1, 2, 3))
    return f'<span class="rel {rel}"><span aria-hidden="true">{bars}</span>{LABEL[rel]}</span>'


def row(p):
    thumb = (f'<img src="figures/{p["figures"][0]["file"]}" alt="" loading="lazy">'
             if p["figures"] else "")
    abstract = "" if p["full_text"] else "<span>Abstract only</span>"
    return (f'<div class="row {p["relevance"]}" data-key="{p["key"]}" data-rel="{p["relevance"]}">'
            f'<div><div class="meta">{meter(p["relevance"])}<span>{E(p["topic"])}</span>{abstract}'
            f'<label class="mark"><input type="checkbox">Read</label></div>'
            f'<h3><a href="papers/{p["key"]}.html" target="_blank">{E(p["title"])}</a></h3>'
            f'<div class="muted">{E(p["authors"])}</div><p>{E(p["use"])}</p></div>'
            f"<div>{thumb}</div></div>")


def paper(p):
    figures = "".join(
        f'<figure><button type="button" aria-label="Enlarge {E(f["label"])}">'
        f'<img src="../figures/{f["file"]}" alt="{E(f["label"])}"></button>'
        f'<figcaption><b>{E(f["label"])}.</b> {E(f["why"])}</figcaption></figure>'
        for f in p["figures"])
    link = (f'<p><a href="{E(p["url"])}">Read the full paper</a></p>'
            if p["url"].startswith(("https://", "http://")) else "")
    note = ("" if p["full_text"] else
            '<p class="note">Based on the abstract only. The full text was not available.</p>')
    points = "".join(f"<li>{E(x)}</li>" for x in p["points"])
    return (f'<article><p><a href="../index.html">All papers</a></p>'
            f'<h1>{E(p["title"])}</h1>'
            f'<p class="muted">{E(p["authors"])}<br>Published {E(p["published"] or "date unknown")}, '
            f'saved {day(p["saved"])}</p>'
            f'<p>{meter(p["relevance"])}<br>{E(p["reason"])}</p>'
            f'<button type="button" class="btn" id="mark" data-key="{p["key"]}">Mark as read</button>{note}'
            f'<div class="use"><h2>How you can use it</h2><p>{E(p["use"])}</p></div>'
            f'<h2>What they did and found</h2><p>{E(p["gist"])}</p><ul>{points}</ul>{figures}'
            f'<h2>Main limitation</h2><p>{E(p["limitations"])}</p>{link}</article>'
            f'<dialog><img alt=""></dialog><script>{PAPER_JS}</script>')


def build(papers, docs: Path):
    (docs / "papers").mkdir(parents=True, exist_ok=True)
    (docs / "style.css").write_text(CSS)
    (docs / ".nojekyll").touch()
    ordered = sorted(papers, key=lambda p: (p["saved"], LEVEL[p["relevance"]]), reverse=True)
    days = {}
    for p in ordered:
        days.setdefault(p["saved"], []).append(p)
        (docs / "papers" / f'{p["key"]}.html').write_text(page(p["title"], paper(p), "../"))
    sections = "".join(
        f'<section><h2 class="day">Saved {day(d)}</h2>{"".join(map(row, group))}</section>'
        for d, group in days.items())
    count = {k: sum(p["relevance"] == k for p in papers) for k in LABEL}
    tabs = (f'<button type="button" data-filter="" aria-pressed="true">All {len(papers)}</button>'
            + "".join(f'<button type="button" data-filter="{k}" aria-pressed="false">'
                      f"{v} {count[k]}</button>" for k, v in LABEL.items()))
    body = (f'<h1>Paper digest</h1><div class="tools">{tabs}'
            f'<button type="button" id="unread" aria-pressed="false">Unread only</button></div>'
            f'<div class="tools"><input id="q" type="search" placeholder="Search title, author or topic" '
            f'aria-label="Search papers"></div>{sections}'
            f'<p id="empty" class="muted" hidden>No papers match. Clear the search or choose All.</p>'
            f"<script>{INDEX_JS}</script>")
    (docs / "index.html").write_text(page("Paper digest", body))
