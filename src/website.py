"""Build the static website in docs/ from the saved summaries. No network, no Claude."""
import datetime as dt
import html
import re
from pathlib import Path

E = html.escape
LABEL = {"Yes": "Relevant", "Partly": "Partly relevant", "No": "Not relevant"}
LEVEL = {"Yes": 3, "Partly": 2, "No": 1}

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=IBM+Plex+Sans:wght@400;500;600&family=Literata:wght@400;600;700&display=swap">')

# Design: a reading queue for triage. Colors come from H&E staining (hematoxylin ink,
# eosin pink); relevance is a stain-intensity dot. Layout: a wide, left-aligned worklist;
# each paper is one reading column with a section outline beside it on wide screens.
CSS = """
:root{--paper:#faf8fc;--surface:#fff;--ink:#1f1b3a;--muted:#66627f;--faint:#b8b3cc;--line:#e6e1ee;
--hema:#3c3489;--eosin:#d1447c;--wash:#fce9f1;color-scheme:light;
--serif:'Literata',Georgia,serif;--sans:'IBM Plex Sans',system-ui,sans-serif}
@media(prefers-color-scheme:dark){:root{--paper:#15122a;--surface:#1e1a36;--ink:#ede9fa;
--muted:#a8a3c4;--faint:#5b5680;--line:#342f52;--hema:#a99bf5;--eosin:#f07aa8;--wash:#36203a;
color-scheme:dark}}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--sans)}
main{max-width:80rem;margin:0 auto;padding:2.5rem 1.25rem 5rem}
a{color:var(--hema)}
:focus-visible{outline:3px solid var(--eosin);outline-offset:2px}
h1,h2,h3{font-family:var(--serif);line-height:1.2;text-wrap:balance}
.muted{color:var(--muted)}

/* Index */
.masthead h1{font-size:2.4rem;margin:0;letter-spacing:-.01em}
.status{margin:.5rem 0 0;color:var(--muted);max-width:42rem}
.tools{display:flex;flex-wrap:wrap;gap:.75rem 1rem;align-items:center;margin:1.75rem 0 1rem}
#q{font:inherit;flex:1 1 16rem;max-width:26rem;padding:.5rem .8rem;border:1px solid var(--line);
border-radius:.5rem;background:var(--surface);color:var(--ink)}
.toggle,.btn{font:500 .92rem var(--sans);padding:.5rem .9rem;border:1px solid var(--line);border-radius:.5rem;
background:var(--surface);color:var(--ink);cursor:pointer}
.toggle[aria-pressed=true],.btn[aria-pressed=true]{background:var(--hema);border-color:var(--hema);color:var(--paper)}

#list{width:100%;border-collapse:separate;border-spacing:0}
#list th{position:sticky;top:0;z-index:2;background:var(--paper);text-align:left;padding:.6rem .8rem;
border-bottom:2px solid var(--ink);font:600 .85rem var(--sans);white-space:nowrap}
#list th .sort{font:inherit;background:none;border:0;padding:0;color:var(--muted);cursor:pointer}
#list th[aria-sort] .sort{color:var(--ink)}
#list th[aria-sort=ascending] .sort::after{content:" \\2191"}
#list th[aria-sort=descending] .sort::after{content:" \\2193"}
.filter{position:relative;display:inline-block;font-weight:400}
.fbtn{font:500 .8rem var(--sans);margin-left:.4rem;padding:.15rem .5rem;border:1px solid var(--line);
border-radius:.3rem;background:var(--surface);color:var(--muted);cursor:pointer}
.fbtn.active{background:var(--hema);border-color:var(--hema);color:var(--paper)}
.menu{position:absolute;top:calc(100% + .4rem);left:0;z-index:5;min-width:14.5rem;padding:.4rem;
background:var(--surface);border:1px solid var(--line);border-radius:.5rem;
box-shadow:0 8px 24px rgb(31 27 58/.16);font:400 .92rem var(--sans);text-align:left;white-space:nowrap}
th .menu{left:auto;right:0}
.opt{display:flex;align-items:center;gap:.55rem;padding:.45rem .5rem;border-radius:.3rem;cursor:pointer;
color:var(--ink);font-weight:500}
.opt:hover{background:color-mix(in srgb,var(--hema) 7%,transparent)}
.opt input{accent-color:var(--hema);margin:0}
.opt small{margin-left:auto;padding-left:1rem;color:var(--muted);font-size:inherit}
.linkbtn{font:inherit;background:none;border:0;color:var(--hema);text-decoration:underline;padding:.45rem .5rem;cursor:pointer}
.tools .filter{display:none}
.tools .fbtn{margin:0;padding:.5rem .9rem;font-size:.92rem;border-radius:.5rem}
#list td{vertical-align:top;padding:1rem .8rem;border-bottom:1px solid var(--line)}
#list tbody tr{cursor:pointer}
#list tbody tr:hover{background:color-mix(in srgb,var(--hema) 5%,transparent)}
#list tr.Yes{background:var(--wash)}
#list tr.read{opacity:.5}
td.paper-cell{min-width:17rem}
td a.title{font:600 1.12rem/1.3 var(--serif);color:var(--ink);text-decoration:none}
td a.title:hover{text-decoration:underline}
.why{margin:.35rem 0 0;color:var(--muted);font-size:.9rem;max-width:36rem}
.tag{display:inline-block;margin-left:.5rem;padding:0 .45rem;border:1px solid var(--faint);border-radius:.3rem;
font:400 .78rem var(--sans);color:var(--muted);white-space:nowrap;vertical-align:.1em}
td.num{white-space:nowrap;font-variant-numeric:tabular-nums}
.stain{display:inline-flex;align-items:center;gap:.5rem;font-weight:600;white-space:nowrap}
.ball{width:1rem;height:1rem;border-radius:50%;border:2px solid var(--eosin);flex:none}
.Yes .ball{background:var(--eosin)}
.Partly .ball{background:conic-gradient(var(--eosin) 0 50%,transparent 0)}
.No .ball{border-color:var(--faint)}

/* Paper page */
.layout{display:grid;grid-template-columns:minmax(0,1fr);gap:0 3.5rem;justify-content:center}
.outline{display:none}
@media(min-width:1150px){
.layout{grid-template-columns:minmax(0,44rem) 14rem}
.outline{display:block;position:sticky;top:2rem;align-self:start;font-size:.9rem;padding-top:3.2rem}}
.outline a{display:block;padding:.3rem 0 .3rem .8rem;border-left:2px solid var(--line);color:var(--muted);text-decoration:none}
.outline a:hover{color:var(--ink)}
.outline a[aria-current=true]{border-left-color:var(--eosin);color:var(--ink);font-weight:600}
.back{font-size:.92rem}
article{font-family:var(--serif);font-size:1.07rem;line-height:1.7}
article h1{font-size:2.1rem;margin:.8rem 0 .6rem}
article h2{font-size:1.4rem;margin:2.6rem 0 .6rem;scroll-margin-top:1.5rem}
article h3{font-size:1.1rem;margin:1.6rem 0 .3rem}
article p{margin:.6rem 0}
article li{margin-bottom:.4rem}
.byline{font:.95rem/1.5 var(--sans);color:var(--muted);margin:0}
.verdict{display:flex;gap:.6rem 1.2rem;align-items:flex-start;flex-wrap:wrap;margin:1.4rem 0;padding:1rem 0;
border-block:1px solid var(--line);font-family:var(--sans)}
.verdict p{margin:0;flex:1 1 20rem}
.use{background:var(--wash);border-radius:.6rem;padding:1.1rem 1.4rem 1.2rem;margin:1.8rem 0}
.use h2{margin:0 0 .4rem}.use p{margin:0}
.note{font-family:var(--sans);border:1px solid var(--eosin);border-radius:.5rem;padding:.6rem 1rem}
.dataset{border-top:1px solid var(--line);padding:.9rem 0}
.dataset h3{margin:0 0 .4rem;font-size:1.05rem}
.dataset dl{display:grid;grid-template-columns:5.2rem minmax(0,1fr);gap:.2rem .8rem;margin:0;font:.92rem/1.5 var(--sans)}
.dataset dt{color:var(--muted)}.dataset dd{margin:0}
.tech{display:grid;grid-template-columns:9.5rem minmax(0,1fr);gap:0 1.2rem;margin:0;font:.95rem/1.55 var(--sans)}
.tech dt,.tech dd{border-top:1px solid var(--line);padding:.65rem 0}
.tech dt{font-weight:600}.tech dd{margin:0}
.walk{font:.95rem/1.6 var(--sans);margin:.7rem 0 1.6rem}.walk p{margin:.4rem 0}
details.deep{margin:2.4rem 0 1rem}
details.deep>summary{cursor:pointer;list-style:none;padding:1rem 1.2rem;border:1px solid var(--line);
border-radius:.6rem;background:var(--surface);font:500 .95rem/1.4 var(--sans)}
details.deep>summary::-webkit-details-marker{display:none}
details.deep>summary::before{content:"+";display:inline-block;width:1.4rem;color:var(--eosin);font-weight:700}
details.deep[open]>summary::before{content:"\\2212"}
details.deep>summary b{font:700 1.15rem var(--serif);margin-right:.6rem}
details.deep>summary span{color:var(--muted)}
details.deep[open]>summary{margin-bottom:.5rem}
.flow{list-style:none;margin:1rem 0;padding:0;counter-reset:s}
.flow li{counter-increment:s;position:relative;padding:0 0 1.2rem 2.8rem;margin:0}
.flow li::before{content:counter(s);position:absolute;left:0;top:.15rem;width:1.8rem;height:1.8rem;border-radius:50%;
background:var(--hema);color:var(--paper);font:600 .85rem/1.8rem var(--sans);text-align:center}
.flow li::after{content:"";position:absolute;left:.85rem;top:2.1rem;bottom:.2rem;width:2px;background:var(--line)}
.flow li:last-child::after{display:none}
.flow b{display:block;font-size:1.05rem}
figure{margin:1.6rem 0}
figure button{padding:0;border:1px solid var(--line);border-radius:.4rem;background:#fff;cursor:zoom-in;
display:block;width:100%;overflow:hidden}
figure img{display:block;width:100%}
figcaption{font:.9rem/1.5 var(--sans);color:var(--muted);margin-top:.5rem}
dialog{border:0;padding:0;max-width:96vw;max-height:94vh;overflow:auto;background:#fff;cursor:zoom-out}
dialog::backdrop{background:#000c}
dialog img{display:block;width:max(100%,900px)}

@media(max-width:600px){.tech{grid-template-columns:minmax(0,1fr)}.tech dt{border-bottom:0;padding-bottom:0}.tech dd{border-top:0;padding-top:.1rem}}
@media(max-width:900px){
.masthead h1{font-size:2rem}article h1{font-size:1.7rem}
#list thead{display:none}
#list,#list tbody,#list tr,#list td{display:block}
#list tr{padding:1rem .3rem;border-bottom:1px solid var(--line)}
#list td{border:0;padding:.15rem .3rem}
#list td[data-label]::before{content:attr(data-label) ": ";color:var(--muted)}
#list td.rel-cell::before{content:none}
#list td.plain::before{content:none}
.tools .filter{display:inline-block}
#list td.plain{color:var(--muted)}
#list td.num,#list td.rel-cell,#list td.read-cell{display:inline-block;margin-right:1.1rem}
#list td.paper-cell{min-width:0;padding-bottom:.4rem}
}
"""

INDEX_JS = """
const rows=[...document.querySelectorAll('#list tbody tr')],q=document.getElementById('q'),
 unread=document.getElementById('unread'),filters=[...document.querySelectorAll('.filter')],
 levels=['Yes','Partly','No'],selected=new Set(levels);
const get=k=>{try{return localStorage.getItem('read-'+k)==='1'}catch(e){return false}},
 set=(k,v)=>{try{localStorage.setItem('read-'+k,v?'1':'0')}catch(e){}};
function filter(){
 const text=q.value.toLowerCase(),onlyUnread=unread.getAttribute('aria-pressed')==='true';
 rows.forEach(r=>r.hidden=!((r.textContent+' '+(r.dataset.topic||'')).toLowerCase().includes(text)
  &&selected.has(r.dataset.rel)&&!(onlyUnread&&r.classList.contains('read'))));
 document.getElementById('empty').hidden=rows.some(r=>!r.hidden)}
function showLevels(){
 filters.forEach(f=>{f.querySelectorAll('.opt input').forEach(b=>b.checked=selected.has(b.value));
  const on=selected.size<levels.length,btn=f.querySelector('.fbtn');
  btn.classList.toggle('active',on);btn.querySelector('.fcount').textContent=on?selected.size+' of '+levels.length:''});
 filter()}
function closeMenus(){filters.forEach(f=>{f.querySelector('.menu').hidden=true;f.querySelector('.fbtn').setAttribute('aria-expanded','false')})}
filters.forEach(f=>{const btn=f.querySelector('.fbtn'),menu=f.querySelector('.menu');
 btn.onclick=()=>{const open=menu.hidden;closeMenus();menu.hidden=!open;btn.setAttribute('aria-expanded',String(open))};
 f.querySelectorAll('.opt input').forEach(b=>b.onchange=()=>{b.checked?selected.add(b.value):selected.delete(b.value);showLevels()});
 f.querySelector('[data-all]').onclick=()=>{levels.forEach(v=>selected.add(v));showLevels()}});
addEventListener('click',e=>{if(!e.target.closest('.filter'))closeMenus()});
addEventListener('keydown',e=>{if(e.key==='Escape')closeMenus()});
function sync(){rows.forEach(r=>{const v=get(r.dataset.key);r.querySelector('input').checked=v;r.classList.toggle('read',v)});filter()}
q.oninput=filter;
unread.onclick=()=>{unread.setAttribute('aria-pressed',unread.getAttribute('aria-pressed')!=='true');filter()};
rows.forEach(r=>{r.querySelector('input').onchange=e=>{set(r.dataset.key,e.target.checked);sync()};
 r.onclick=e=>{if(!e.target.closest('a,input,label'))r.querySelector('a').click()}});
const body=document.querySelector('#list tbody'),heads=[...document.querySelectorAll('th[data-col]')];
heads.forEach(h=>h.querySelector('.sort').onclick=()=>{const i=+h.dataset.col,up=h.getAttribute('aria-sort')!=='ascending';
 heads.forEach(x=>x.removeAttribute('aria-sort'));h.setAttribute('aria-sort',up?'ascending':'descending');
 rows.sort((a,b)=>(up?1:-1)*(a.cells[i].dataset.sort||'').localeCompare(b.cells[i].dataset.sort||''));
 rows.forEach(r=>body.append(r))});
addEventListener('storage',sync);addEventListener('pageshow',sync);showLevels();sync();
"""

PAPER_JS = """
const links=[...document.querySelectorAll('.outline a')];
const b=document.getElementById('mark'),k='read-'+b.dataset.key;
const show=v=>{b.setAttribute('aria-pressed',v);b.textContent=v?'Marked as read':'Mark as read'};
let v=false;try{v=localStorage.getItem(k)==='1'}catch(e){}show(v);
b.onclick=()=>{v=!v;try{localStorage.setItem(k,v?'1':'0')}catch(e){}show(v)};
const d=document.querySelector('dialog'),big=d.querySelector('img');
document.querySelectorAll('figure button').forEach(f=>f.onclick=()=>{const i=f.querySelector('img');
big.src=i.src;big.alt=i.alt;d.showModal()});
d.onclick=()=>d.close();
const deep=document.querySelector('details.deep');
const openFor=id=>{const t=id&&document.getElementById(id);if(t&&deep&&deep.contains(t))deep.open=true};
links.forEach(a=>a.addEventListener('click',()=>openFor(a.hash.slice(1))));
addEventListener('hashchange',()=>openFor(location.hash.slice(1)));openFor(location.hash.slice(1));
if(links.length&&'IntersectionObserver' in window){
 const by=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){
  links.forEach(l=>l.removeAttribute('aria-current'));by.get(e.target.id).setAttribute('aria-current','true')}}),
  {rootMargin:'0px 0px -70% 0px'});
 document.querySelectorAll('article h2[id]').forEach(h=>io.observe(h))}
"""


def page(title, body, root=""):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{E(title)}</title>'
            f'{FONTS}<link rel="stylesheet" href="{root}style.css"></head>'
            f"<body><main>{body}</main></body></html>")


def stain(rel):
    """Relevance as a stain-intensity dot: full, half or empty, plus the words."""
    return f'<span class="stain {rel}"><i class="ball" aria-hidden="true"></i>{LABEL[rel]}</span>'


def nice(iso):
    """2026-04-11 -> 11 Apr 2026, 2026-04 -> Apr 2026, 2026 -> 2026; anything else as given."""
    m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", re.sub(r"T.*", "", iso or ""))
    if not m:
        return iso or "Unknown"
    year, month, day = m.groups()
    try:
        name = dt.date(int(year), int(month or 1), 1).strftime("%b")
    except ValueError:
        return iso
    return f"{int(day)} {name} {year}" if day else (f"{name} {year}" if month else year)


def row(p):
    journal = p.get("journal") or "Unknown"
    tag = "" if p["full_text"] else '<span class="tag">Abstract only</span>'

    def cell(label, sort, content, cls=""):
        return (f'<td class="{cls}" data-label="{label}" '
                f'data-sort="{E(str(sort).lower())}">{content}</td>')

    return (f'<tr class="{p["relevance"]}" data-key="{p["key"]}" data-rel="{p["relevance"]}" '
            f'data-topic="{E(p["topic"])}">'
            f'<td class="paper-cell" data-sort="{E(p["title"].lower())}">'
            f'<a class="title" href="papers/{p["key"]}.html" target="_blank">{E(p["title"])}</a>{tag}'
            f'<p class="why">{E(p["reason"])}</p></td>'
            + cell("Authors", p["authors"], E(p["authors"]), "plain")
            + cell("Journal", journal, E(journal), "plain")
            + cell("Published", p["published"], E(nice(p["published"])), "num")
            + cell("Added", p["saved"], E(nice(p["saved"])), "num")
            + cell("Relevance", LEVEL[p["relevance"]], stain(p["relevance"]), "rel-cell")
            + '<td class="read-cell" data-label="Read"><input type="checkbox" aria-label="Mark as read"></td></tr>')


class Outline:
    """Collects the section headings of one paper so the page can link to them."""

    def __init__(self):
        self.items = []

    def h2(self, text):
        anchor = f"s{len(self.items) + 1}"
        self.items.append((anchor, text))
        return f'<h2 id="{anchor}">{E(text)}</h2>'

    def nav(self):
        links = "".join(f'<a href="#{a}">{E(t)}</a>' for a, t in self.items)
        return f'<nav class="outline" aria-label="On this page">{links}</nav>'


def figure(f):
    return (f'<figure><button type="button" aria-label="Enlarge {E(f["label"])}">'
            f'<img src="../figures/{f["file"]}" alt="{E(f["label"])}" loading="lazy"></button>'
            f'<figcaption><b>{E(f["label"])}.</b> {E(f["why"])}</figcaption></figure>'
            + walkthrough(f))


def walkthrough(f):
    if not (f.get("reading") or f.get("takeaway")):
        return ""
    return ('<div class="walk">'
            + (f'<p><b>How to read it.</b> {E(f["reading"])}</p>' if f.get("reading") else "")
            + (f'<p><b>What it shows.</b> {E(f["takeaway"])}</p>' if f.get("takeaway") else "")
            + "</div>")


def paragraphs(text):
    return "".join(f"<p>{E(x)}</p>" for x in text.split("\n") if x.strip())


def datasets(p, o):
    if not p.get("datasets"):
        return ""
    labels = (("contents", "Contents"), ("size", "Size"), ("role", "Role"), ("access", "Access"))
    items = "".join(
        f'<div class="dataset"><h3>{E(d["name"])}</h3><dl>'
        + "".join(f"<dt>{name}</dt><dd>{E(d[key])}</dd>" for key, name in labels)
        + "</dl></div>" for d in p["datasets"])
    return o.h2("Data used") + items


def architecture(p, o):
    a = p.get("architecture")
    if not a:
        return ""
    steps = "".join(f'<li><b>{E(s["name"])}</b>{E(s["detail"])}</li>' for s in a["steps"])
    return (o.h2("Architecture design") + paragraphs(a["overview"]) + f'<ol class="flow">{steps}</ol>'
            f'<h3>Training and evaluation</h3>{paragraphs(a["training"])}')


def technical(p, o):
    if not p.get("technical"):
        return ""
    items = "".join(f'<dt>{E(t["aspect"])}</dt><dd>{E(t["detail"])}</dd>' for t in p["technical"])
    return o.h2("Technical details") + f'<dl class="tech">{items}</dl>'


def application(p, o):
    a = p.get("application")
    if not a:
        return ""
    steps = "".join(f"<li>{E(x)}</li>" for x in a["steps"])
    return (o.h2("Using it in your project") + paragraphs(a["fit"])
            + f"<h3>What to try first</h3><ol>{steps}</ol>"
            f'<h3>What you would need</h3>{paragraphs(a["needs"])}'
            f'<h3>What may not carry over</h3>{paragraphs(a["mismatch"])}')


def deep_dive(p, o):
    """Everything beyond the one-minute summary, folded away until asked for."""
    by_n = {f.get("n", i): f for i, f in enumerate(p["figures"], 1)}
    used, results = set(), ""
    for s in p.get("sections", []):
        shown = [n for n in s["figures"] if n in by_n and n not in used]
        used.update(shown)
        results += (o.h2(s["heading"]) + paragraphs(s["text"])
                    + "".join(figure(by_n[n]) for n in shown))
    rest = "".join(figure(f) for n, f in by_n.items() if n not in used)
    if rest and results:
        rest = o.h2("More figures and tables") + rest
    body = (datasets(p, o) + architecture(p, o) + technical(p, o) + results + rest
            + application(p, o))
    if not body:
        return ""
    return ('<details class="deep"><summary><b>Deep dive</b>'
            '<span>Data, architecture, technical details, results and a plan for using it</span>'
            f"</summary>{body}</details>")


def paper(p):
    o = Outline()
    points = "".join(f"<li>{E(x)}</li>" for x in p["points"])
    gist = o.h2("Gist") + f'<p>{E(p["gist"])}</p><ul>{points}</ul>'
    use = f'<div class="use">{o.h2("How you can use it")}<p>{E(p["use"])}</p></div>'
    limits = o.h2("Main limitation") + f'<p>{E(p["limitations"])}</p>'
    deep = deep_dive(p, o)

    link = (f'<p><a href="{E(p["url"])}">Read the full paper</a></p>'
            if p["url"].startswith(("https://", "http://")) else "")
    note = ("" if p["full_text"] else
            '<p class="note">Based on the abstract only. The full text was not available.</p>')
    journal = f'{E(p["journal"])}<br>' if p.get("journal") else ""
    head = (f'<p class="back"><a href="../index.html">All papers</a></p><h1>{E(p["title"])}</h1>'
            f'<p class="byline">{E(p["authors"])}<br>{journal}'
            f'Published {E(nice(p["published"]))}, added {E(nice(p["saved"]))}</p>'
            f'<div class="verdict">{stain(p["relevance"])}<p>{E(p["reason"])}</p>'
            f'<button type="button" class="btn" id="mark" data-key="{p["key"]}">Mark as read</button></div>{note}')
    return (f'<div class="layout"><article>{head}{gist}{use}{limits}{deep}{link}'
            f'</article>{o.nav()}</div><dialog><img alt=""></dialog><script>{PAPER_JS}</script>')


def status_line(papers):
    if not papers:
        return "No papers yet. Save one to your Zotero Inbox and it appears here the next weekday morning."
    count = {k: sum(p["relevance"] == k for p in papers) for k in LABEL}
    updated = max((p.get("summarized", "") for p in papers), default="")
    when = f"Updated {nice(updated)}. " if updated else ""
    return (f'{when}{len(papers)} papers: {count["Yes"]} relevant, {count["Partly"]} partly relevant, '
            f'{count["No"]} not relevant.')


def relevance_filter(count, label):
    """A dropdown of checkboxes: show any combination of the three relevance levels."""
    options = "".join(
        f'<label class="opt {k}"><input type="checkbox" value="{k}" checked>'
        f'<i class="ball" aria-hidden="true"></i>{LABEL[k]}<small>{count[k]}</small></label>'
        for k in LABEL)
    return (f'<div class="filter"><button type="button" class="fbtn" aria-haspopup="true" '
            f'aria-expanded="false" aria-label="Filter by relevance">{label} <span class="fcount"></span></button>'
            f'<div class="menu" role="group" aria-label="Show papers that are" hidden>{options}'
            f'<button type="button" class="linkbtn" data-all>Show all</button></div></div>')


def build(papers, docs: Path):
    (docs / "papers").mkdir(parents=True, exist_ok=True)
    (docs / "style.css").write_text(CSS)
    (docs / ".nojekyll").touch()
    ordered = sorted(papers, key=lambda p: (p["saved"], LEVEL[p["relevance"]]), reverse=True)
    for p in ordered:
        (docs / "papers" / f'{p["key"]}.html').write_text(page(p["title"], paper(p), "../"))
    count = {k: sum(p["relevance"] == k for p in papers) for k in LABEL}
    heads = ("Paper", "Authors", "Journal", "Published", "Added", "Relevance")
    head = "".join(
        f'<th data-col="{i}"{" aria-sort=\'descending\'" if h == "Added" else ""}>'
        f'<button type="button" class="sort">{h}</button>'
        f'{relevance_filter(count, "Filter") if h == "Relevance" else ""}</th>'
        for i, h in enumerate(heads))
    table = (f'<table id="list"><thead><tr>{head}<th>Read</th></tr></thead>'
             f'<tbody>{"".join(map(row, ordered))}</tbody></table>')
    body = (f'<header class="masthead"><h1>Paper digest</h1><p class="status">{E(status_line(papers))}</p></header>'
            f'<div class="tools">{relevance_filter(count, "Filter by relevance")}'
            f'<button type="button" class="toggle" id="unread" aria-pressed="false">Unread only</button>'
            f'<input id="q" type="search" placeholder="Search title, author or topic" '
            f'aria-label="Search papers"></div>{table}'
            f'<p id="empty" class="muted" hidden>No papers match. Clear the search, or open the relevance filter and choose Show all.</p>'
            f"<script>{INDEX_JS}</script>")
    (docs / "index.html").write_text(page("Paper digest", body))
