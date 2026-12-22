#!/usr/bin/env python3
"""Step 3. Generate site/ from content/ (pages, places, events) and the media manifest.
Plain HTML + CSS + a small search script. All links relative, so it works under /noroads-wiki/."""
import json, os, re, sys, html, glob, shutil, datetime, collections
sys.path.insert(0, os.path.dirname(__file__))
from config import *

SECTIONS = [
 ("trails", "Trails and rides", "Tours and ride formats: what the route is like, dates, prices, who rode."),
 ("roadtrips", "Road-trip logs", "Long rides and route choices, with real times against the maps."),
 ("places", "Places guide", "Where to eat, stay, fuel, fix a bike and what the road is like, by region."),
 ("gear", "Gear guide", "Helmets, boots, gloves, bags: member verdicts and prices at the date said."),
 ("buy", "Where to buy and import", "Shops, import routes and customs experience."),
 ("bikes", "Bikes and mods", "Ownership notes, stock and delivery, service."),
 ("workshops", "Workshops and fixes", "Service centres, repair shops and roadside fixes."),
 ("rules", "Rules, permits, etiquette", "Fines, permits, expressway rules, checkpost conduct."),
 ("training", "Skills and training", "The Academy and technique threads."),
 ("events", "Events and calendar", "Tour archive, demo rides, announcements."),
 ("glossary", "Glossary", "Group words."),
]
SECT = {s: (t, d) for s, t, d in SECTIONS}
REGION_GROUPS = {  # region label in places.jsonl -> (slug, title)
 "Kanakapura": ("kanakapura", "Kanakapura and Wild Rock"), "Bengaluru": ("bengaluru", "Bengaluru and around"),
 "Nandi Hills": ("bengaluru", "Bengaluru and around"), "Bidadi": ("bengaluru", "Bengaluru and around"),
 "Shoolagiri": ("bengaluru", "Bengaluru and around"), "Denkanikottai": ("bengaluru", "Bengaluru and around"),
 "Coorg": ("coorg", "Coorg"), "Kodagu": ("coorg", "Coorg"),
 "Goa": ("maharashtra-goa", "Goa and Maharashtra"), "Maharashtra": ("maharashtra-goa", "Goa and Maharashtra"),
 "Nilgiris": ("nilgiris", "Nilgiris and Masinagudi"), "Masinagudi": ("nilgiris", "Nilgiris and Masinagudi"),
 "Sakleshpur": ("coast", "Sakleshpur, Charmadi and the coast"), "Charmadi": ("coast", "Sakleshpur, Charmadi and the coast"),
 "Coast": ("coast", "Sakleshpur, Charmadi and the coast"),
 "Kalasa": ("kalasa", "Kalasa and the Malnad"), "Bhadra": ("kalasa", "Kalasa and the Malnad"),
 "Kabini": ("kabini", "Kabini"), "Karnataka forests": ("karnataka-forests", "Karnataka forest areas"),
 "Hospet to Chhatrapati Sambhaji Nagar": ("rajasthan", "The highway north: Maharashtra to Rajasthan"),
 "Rajasthan": ("rajasthan", "The highway north: Maharashtra to Rajasthan"),
 "Haryana and Punjab": ("himachal", "Chandigarh and Himachal"), "Chandigarh": ("himachal", "Chandigarh and Himachal"),
 "Himachal": ("himachal", "Chandigarh and Himachal"), "Kinnaur": ("himachal", "Chandigarh and Himachal"),
 "Kunzum and Leh road": ("himachal", "Chandigarh and Himachal"), "Jammu and Kashmir": ("himachal", "Chandigarh and Himachal"),
 "Spiti": ("spiti", "Spiti"), "Ladakh": ("ladakh", "Ladakh and Manali"), "Leh": ("ladakh", "Ladakh and Manali"),
 "Manali": ("ladakh", "Ladakh and Manali"), "Abroad": ("abroad", "Gear stores abroad"),
}
CATS = ["Eat", "Stay", "Fuel", "Mechanics", "Gear shops", "Roads & tips"]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
def dfmt(d):
    y, m, dd = d.split("-"); return f"{int(dd)} {MONTHS[int(m)-1]} {y}"
def esc(s): return html.escape(str(s), quote=True)

# ---------- load content
pages = {}
for f in sorted(glob.glob(f"{CONTENT}/pages/*.md")):
    t = open(f).read(); _, fm, body = t.split("---\n", 2)
    meta = {}
    for ln in fm.strip().splitlines():
        k, v = ln.split(":", 1); meta[k.strip()] = v.strip()
    slug = os.path.basename(f)[:-3]
    meta.update(slug=slug, body=body, url=f"{meta['section']}/{slug}.html"); pages[slug] = meta
places = [json.loads(l) for l in open(f"{CONTENT}/places.jsonl") if l.strip()]
events = [json.loads(l) for l in open(f"{CONTENT}/events.jsonl") if l.strip()]
man = json.load(open(f"{WORK}/media-manifest.json")) if os.path.exists(f"{WORK}/media-manifest.json") else {}
sender_of = {}
for _k in GROUPS:
    for _l in open(f"{WORK}/{_k}.jsonl"):
        _r = json.loads(_l); sender_of[_r["id"]] = _r["sender"]
done = [dict(v, id=k, sender=sender_of.get(k, "a member")) for k, v in man.items() if v.get("status") == "done"]

# ---------- message counts per page (from the work folder; text never leaves it)
msgs = []
for key in GROUPS:
    for l in open(f"{WORK}/{key}.jsonl"):
        r = json.loads(l); msgs.append((r["t"][:10], (r.get("text") or "").lower()))
def count_for(meta):
    kw = re.compile(meta.get("keywords", "zzzzzz"), re.I)
    ranges = []
    for part in meta.get("dates", "").split(","):
        if ".." in part: a, b = part.strip().split(".."); ranges.append((a, b))
    n = 0
    for d, t in msgs:
        if ranges and not any(a <= d <= b for a, b in ranges): continue
        if kw.search(t): n += 1
    return n
for p in pages.values(): p["msgs"] = count_for(p)

# ---------- markdown (small subset)
def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    def wl(m):
        tgt, _, txt = m.group(1).partition("|")
        return f'<a href="@@{tgt.strip()}@@">{txt or tgt}</a>'
    s = re.sub(r"\[\[(.+?)\]\]", wl, s)
    s = s.replace("\\*", "*")
    return s
def md(body):
    out, lst = [], False
    for ln in body.strip().splitlines():
        if ln.startswith("- "):
            if not lst: out.append("<ul>"); lst = True
            out.append(f"<li>{inline(ln[2:])}</li>"); continue
        if lst: out.append("</ul>"); lst = False
        if ln.startswith("## "): out.append(f"<h2>{inline(ln[3:])}</h2>")
        elif ln.startswith("### "): out.append(f"<h3>{inline(ln[4:])}</h3>")
        elif ln.strip(): out.append(f"<p>{inline(ln)}</p>")
    if lst: out.append("</ul>")
    return "\n".join(out)
def url_for(tgt):
    if tgt in pages: return pages[tgt]["url"]
    if tgt.startswith("places-"): return f"places/{tgt[7:]}.html"
    raise KeyError(tgt)
def resolve(h, base):
    return re.sub(r"@@(.+?)@@", lambda m: base + url_for(m.group(1)), h)

# ---------- templates
def layout(title, body, base, desc="", section=None):
    nav = "".join(f'<a href="{base}{s}/index.html"{" class=on" if s==section else ""}>{esc(t)}</a>' for s, t, _ in SECTIONS if s != "places") 
    nav = f'<a href="{base}places/index.html"{" class=on" if section=="places" else ""}>Places guide</a>' + nav
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>{esc(title)} - NOROADS Field Notes</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)} - NOROADS Field Notes"><meta property="og:description" content="{esc(desc)}">
<link rel="stylesheet" href="{base}assets/style.css">
</head><body data-base="{base}">
<header class="top"><div class="bar"><a class="brand" href="{base}index.html">NOROADS <span>Field Notes</span></a>
<form class="search" action="{base}search.html" role="search"><input type="search" name="q" placeholder="Search the notes" aria-label="Search"><button>Go</button></form></div>
<nav class="nav">{nav}<a href="{base}timeline.html">Timeline</a><a href="{base}gallery/index.html">Gallery</a></nav></header>
<main>{body}</main>
<footer><p>Written from what members said in three NOROADS WhatsApp groups, up to 21 Oct 2026. Names are first names only; no phone numbers; no sale contacts. Prices, permits and fines go stale: check before you ride.</p>
<p><a href="{base}about.html">About these notes and how to suggest a change</a></p></footer>
<script src="{base}assets/site.js"></script></body></html>"""

def summary_box(p):
    rows = []
    if p.get("best"): rows.append(("Best for", p["best"]))
    if p.get("hazards"): rows.append(("Hazards", p["hazards"]))
    rows.append(("Last verified", dfmt(p["verified"]) + " (date of the newest message used)"))
    rows.append(("Messages matched", f"{p['msgs']} (by keyword, in the dates covered); facts are cited by date below"))
    return '<dl class="box">' + "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in rows) + "</dl>"

def media_for(meta, limit=12):
    ranges = []
    for part in meta.get("dates", "").split(","):
        if ".." in part: a, b = part.strip().split(".."); ranges.append((a, b))
    if not ranges: return []
    sel = [d for d in sorted(done, key=lambda x: x["t"]) if any(a <= d["t"][:10] <= b for a, b in ranges)]
    return sorted(sel, key=lambda d: (d["sender"] not in ("Arvind", "Zeeshan"), d["t"]))  # organiser's posts first
def thumbs(items, base, limit=12):
    ph = [d for d in items if d["kind"] == "photo"][:limit]; vd = [d for d in items if d["kind"] == "video"][:3]
    h = ""
    if ph:
        h += '<h2>Photos</h2><div class="grid">' + "".join(
            f'<a href="{base}media/img/{d["file"]}.jpg" data-lb><img loading="lazy" src="{base}media/thumb/{d["file"]}.jpg" alt="Photo from the group, {dfmt(d["t"][:10])}"></a>' for d in ph) + "</div>"
    if vd:
        h += '<h2>Video</h2><div class="vids">' + "".join(
            f'<figure><video controls preload="none" poster="{base}media/vid/{d["file"]}.jpg" src="{base}media/vid/{d["file"]}.mp4"></video><figcaption>{dfmt(d["t"][:10])}</figcaption></figure>' for d in vd) + "</div>"
    return h

def write(path, content):
    p = f"{SITE}/{path}"; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(content)

# ---------- clean generated html (keep media)
for d in ["assets"] + [s for s, _, _ in SECTIONS] + ["places", "gallery"]:
    shutil.rmtree(f"{SITE}/{d}", ignore_errors=True)
for f in glob.glob(f"{SITE}/*.html"): os.remove(f)

# ---------- assets
write("assets/style.css", open(os.path.join(os.path.dirname(__file__), "assets/style.css")).read())
write("assets/site.js", open(os.path.join(os.path.dirname(__file__), "assets/site.js")).read())
write("robots.txt", "User-agent: *\nDisallow: /\n")
write(".nojekyll", "")

index_entries = []
# ---------- content pages
for p in pages.values():
    base = "../"
    inner = f'<p class="crumb"><a href="{base}{p["section"]}/index.html">{esc(SECT[p["section"]][0])}</a></p><h1>{esc(p["title"])}</h1><p class="lede">{esc(p["summary"])}</p>'
    inner += summary_box(p) + resolve(md(p["body"]), base) + thumbs(media_for(p), base)
    write(p["url"], layout(p["title"], inner, base, p["summary"], p["section"]))
    index_entries.append(dict(t=p["title"], u=p["url"], s=SECT[p["section"]][0], x=re.sub(r"\s+", " ", p["summary"] + " " + re.sub(r"[#*\[\]|]", " ", p["body"]))[:3000]))

# ---------- places guide
regions = collections.OrderedDict()
for it in sorted(places, key=lambda x: x["date"]):
    slug, title = REGION_GROUPS.get(it["region"], (re.sub(r"[^a-z]+", "-", it["region"].lower()).strip("-"), it["region"]))
    regions.setdefault(slug, dict(title=title, items=[]))["items"].append(it)
for slug, rg in regions.items():
    base = "../"; inner = f'<p class="crumb"><a href="{base}places/index.html">Places guide</a></p><h1>{esc(rg["title"])}</h1>'
    inner += '<p class="lede">What members and the organiser said, by type. Each item shows who said it and when. Business names and places only; no personal numbers.</p>'
    inner += '<ul class="chips">' + "".join(f'<li><a href="#{c.lower().replace(" ","-").replace("&","and")}">{c}</a> {sum(1 for i in rg["items"] if i["cat"]==c)}</li>' for c in CATS if any(i["cat"]==c for i in rg["items"])) + "</ul>"
    for c in CATS:
        its = [i for i in rg["items"] if i["cat"] == c]
        if not its: continue
        inner += f'<h2 id="{c.lower().replace(" ","-").replace("&","and")}">{c}</h2>'
        for i in its:
            inner += f'<article class="item"><h3>{esc(i["name"])}</h3><p>{esc(i["text"])}</p><p class="by">{esc(i["who"])}, {dfmt(i["date"])}</p></article>'
            index_entries.append(dict(t=i["name"], u=f"places/{slug}.html", s="Places: " + rg["title"] + " / " + c, x=i["text"]))
    write(f"places/{slug}.html", layout(rg["title"], inner, base, f"Places guide: {rg['title']}", "places"))
inner = '<h1>Places guide</h1><p class="lede">Eat, stay, fuel, mechanics, gear shops and road notes, by destination. Drawn from every message in the three groups; items are what one member said, unless noted.</p><ul class="cards">'
for slug, rg in sorted(regions.items(), key=lambda kv: kv[1]["title"]):
    cnt = collections.Counter(i["cat"] for i in rg["items"])
    inner += f'<li><a href="{slug}.html"><strong>{esc(rg["title"])}</strong><span>{len(rg["items"])} items: ' + ", ".join(f"{c} {cnt[c]}" for c in CATS if cnt[c]) + "</span></a></li>"
inner += '</ul><p class="note">Fuel is thin on purpose: the groups said very little about fuel stops. Stays and food come mostly from road-trip posts and replies to route questions.</p>'
write("places/index.html", layout("Places guide", inner, "../", "Where to eat, stay, fuel and fix a bike, by region", "places"))

# ---------- section indexes
for s, t, d in SECTIONS:
    if s == "places": continue
    ps = sorted([p for p in pages.values() if p["section"] == s], key=lambda x: x["title"])
    inner = f"<h1>{esc(t)}</h1><p class='lede'>{esc(d)}</p><ul class='cards'>"
    for p in ps:
        inner += f'<li><a href="{p["slug"]}.html"><strong>{esc(p["title"])}</strong><span>{esc(p["summary"])}</span></a></li>'
    if s == "glossary": inner += '<li><a href="people.html"><strong>Who is who</strong><span>Contributors by first name.</span></a></li>'
    if s == "events": inner += '<li><a href="../timeline.html"><strong>Timeline of tours and events</strong><span>Every dated tour and event in one list.</span></a></li>'
    inner += "</ul>"
    write(f"{s}/index.html", layout(t, inner, "../", d, s))

# ---------- people (first names only)
ROLES = {"Arvind": "Organiser and lead guide of NOROADS tours.", "Zeeshan": "Group member; keeps the archive these notes come from.",
         "Gauthaman": "Coach (GMan Rides) who led the Adventure Fest training.", "Muthu": "Wild Rock Outdoors and Moto Park contact for practice sessions."}
cnt = collections.Counter(); first = {}
for k in GROUPS:
    for l in open(f"{WORK}/{k}.jsonl"):
        r = json.loads(l)
        if r["sender"] != "a member" and r["text"]: cnt[r["sender"]] += 1; first.setdefault(r["sender"], r["t"][:10])
items_by = collections.Counter()
for i in places:
    for nm in re.split(r",| and ", i["who"]):
        nm = nm.strip()
        if nm and nm not in ("a member", "others"): items_by[nm] += 1
inner = '<p class="crumb"><a href="index.html">Glossary</a></p><h1>Who is who</h1><p class="lede">Contributors by first name, only where the chat itself shows who wrote a message. Most members are not named here: where the source does not tie a message to a name, the notes say "a member".</p><ul class="cards">'
for nm, n in sorted(cnt.items(), key=lambda kv: -kv[1]):
    if nm in ("Unknown",) or not (nm.isascii() and nm.isalpha() and len(nm) >= 3): continue
    inner += f'<li><a><strong>{esc(nm)}</strong><span>{esc(ROLES.get(nm, "Group member."))} {n} messages in these groups, first seen {dfmt(first[nm])}. {items_by[nm]} Places guide items.</span></a></li>'
inner += "</ul>"
write("glossary/people.html", layout("Who is who", inner, "../", "Contributors by first name", "glossary"))

# ---------- timeline
LINKS = [("hampi","wild-hampi"),("chikmagalur","wild-chikmagalur"),("100k","hundred-k"),("jiffy","jiffy"),("coorg","wild-coorg"),("kabini","wild-kabini"),("adventure fest","adventure-fest"),("for her","adventure-fest"),("cardo","cardo-demo-rides"),("academy","academy")]
bym = collections.OrderedDict()
for e in sorted(events, key=lambda x: x["date"]): bym.setdefault(e["date"][:7], []).append(e)
inner = '<h1>Timeline</h1><p class="lede">Dated tours and events in the groups, oldest first. Each line is built from an announcement or recap.</p>'
for m, es in bym.items():
    inner += f'<h2>{MONTHS[int(m[5:])-1]} {m[:4]}</h2><ul class="tl">'
    for e in es:
        d = dfmt(e["date"]) + (" to " + dfmt(e["end"]) if e.get("end") else "")
        lk = next((pages[s]["url"] for k, s in LINKS if k in e["title"].lower()), None)
        ttl = f'<a href="{lk}">{esc(e["title"])}</a>' if lk else esc(e["title"])
        inner += f'<li><b>{d}</b> {ttl} <i>{e["kind"]}</i><br>{esc(e["text"])}</li>'
        index_entries.append(dict(t=e["title"], u="timeline.html", s="Timeline", x=d + " " + e["text"]))
    inner += "</ul>"
write("timeline.html", layout("Timeline", inner, "", "Tours and events by date"))

# ---------- gallery
bymo = collections.OrderedDict()
for d in sorted(done, key=lambda x: x["t"]): bymo.setdefault(d["t"][:7], []).append(d)
inner = '<h1>Gallery</h1><p class="lede">Photos and clips posted by the organisers, by month. Members\' own photos are not on the site yet: they need each rider\'s ok first.</p><ul class="cards">'
for m, ds in bymo.items():
    inner += f'<li><a href="{m}.html"><strong>{MONTHS[int(m[5:])-1]} {m[:4]}</strong><span>{sum(1 for x in ds if x["kind"]=="photo")} photos, {sum(1 for x in ds if x["kind"]=="video")} videos</span></a></li>'
inner += "</ul>"
if not bymo: inner += "<p>No photos converted yet; the copy from the phone is still running.</p>"
write("gallery/index.html", layout("Gallery", inner, "../", "Photos by month"))
for m, ds in bymo.items():
    inner = f'<p class="crumb"><a href="index.html">Gallery</a></p><h1>{MONTHS[int(m[5:])-1]} {m[:4]}</h1>' + thumbs(ds, "../", limit=500)
    write(f"gallery/{m}.html", layout(f"Gallery {m}", inner, "../", "Photos"))

# ---------- about, home, search, 404
write("about.html", layout("About", '<h1>About these notes</h1><p>This is a field-notes wiki written from three NOROADS WhatsApp groups: Inner Circle, Updates and Academy. Messages run to 21 Oct 2026. Photos and clips are from the organisers.</p><h2>What is left out</h2><ul><li>Phone numbers and contact details of people, including on for-sale posts.</li><li>Personal, family, health and money talk, and arguments.</li><li>Members\' own photos until each rider says yes.</li></ul><h2>Suggest a change</h2><p>Tell the organiser in the group, with the page name. Every page shows a last verified date; prices, permits and fines go stale fast. Where two members disagreed, the page says so.</p><p>This site asks search engines not to list it.</p>', "", "About"))
write("search.html", layout("Search", '<h1>Search</h1><form class="search big" onsubmit="return false"><input id="q" type="search" placeholder="e.g. Kabini, boots, permit" autofocus></form><ul id="res" class="cards"></ul><p id="msg" class="note"></p>', "", "Search the notes"))
write("404.html", layout("Not found", '<h1>Not found</h1><p>That page is not here. Try the <a href="index.html">home page</a> or search.</p>', "", ""))
tot_pages = len(pages)
home = f'<section class="hero"><h1>NOROADS<br>Field Notes</h1><p>Trails, gear, workshops and where to eat, written from what the riders actually said.</p></section>'
home += '<h2>Start here</h2><ul class="cards">'
for s, t, d in SECTIONS:
    n = len(regions) if s == "places" else sum(1 for p in pages.values() if p["section"] == s)
    home += f'<li><a href="{s}/index.html"><strong>{esc(t)}</strong><span>{esc(d)} ({n} {"regions" if s=="places" else "pages"})</span></a></li>'
home += '<li><a href="timeline.html"><strong>Timeline</strong><span>Tours and events by date.</span></a></li><li><a href="gallery/index.html"><strong>Gallery</strong><span>Photos and clips by month.</span></a></li></ul>'
rec = [p for p in pages.values() if p["section"] == "trails"]
home += '<h2>First pages</h2><ul class="cards">' + "".join(f'<li><a href="{p["url"]}"><strong>{esc(p["title"])}</strong><span>{esc(p["summary"])}</span></a></li>' for p in rec[:4]) + "</ul>"
write("index.html", layout("Home", home, "", "Field notes for riders, from the NOROADS groups"))

write("index.json", json.dumps(index_entries, ensure_ascii=False, separators=(",", ":")))
print(f"pages {tot_pages}, place items {len(places)}, regions {len(regions)}, events {len(events)}, search entries {len(index_entries)}, media done {len(done)}")
with open(f"{WORK}/page-counts.json", "w") as f:
    json.dump({p["url"]: p["msgs"] for p in pages.values()}, f, indent=1)
