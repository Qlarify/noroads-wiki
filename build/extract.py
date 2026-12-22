#!/usr/bin/env python3
"""Step 1. Write one clean JSONL per group into WORK (never into this repo).
Fields: id, t (ISO, IST), ts, sender (display first name or 'a member'), text, media{path,mime,caption}.
Phone numbers are removed here already. Messages after the phone backup ends are taken from the
assistant DB (text only)."""
import sqlite3, json, re, os, datetime, sys
sys.path.insert(0, os.path.dirname(__file__))
from config import *

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
def iso(ms): return datetime.datetime.fromtimestamp(ms/1000, IST).strftime("%Y-%m-%dT%H:%M:%S")

mdb = sqlite3.connect(f"file:{MSGSTORE}?mode=ro", uri=True)
adb = sqlite3.connect(f"file:{ASSISTDB}?mode=ro", uri=True)

def first_name(n):
    n = re.sub(r"[^\w\s.'-]", " ", n, flags=re.U).strip()
    n = re.sub(r"\b\d[\d\s]*\b", " ", n).strip()
    return n.split()[0].capitalize() if n.split() else None

# phone -> row, lid -> phone
lid2phone = {}
for lid, jid in mdb.execute("""select l.raw_string, p.user from jid_map m join jid l on l._id=m.lid_row_id join jid p on p._id=m.jid_row_id"""):
    lid2phone[l_ := lid] = jid
def sender_phone(jid_row):
    if jid_row is None: return None
    r = mdb.execute("select raw_string,user,server from jid where _id=?", (jid_row,)).fetchone()
    if not r: return None
    raw, user, server = r
    if server == "lid":
        return lid2phone.get(raw) or ("lid:" + user)
    return user

# build sender -> name by joining messages with the named archives on (time, text start).
# Sources, in order: the assistant archive's speaker labels, then the live archive (WhatsApp display names).
def seg_key(at, text): return (at, (text or "")[:40])
def load_live(key):
    p = f"{WORK}/live-{key}.jsonl"
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
srcmaps = {"assistant.db": {}, "live-archive": {}}
for key, g in GROUPS.items():
    for at, spk, text in adb.execute("select at,speaker,text from segments where source_id=?", (g["src"],)):
        srcmaps["assistant.db"][seg_key(at, text)] = spk
    for r in load_live(key):
        srcmaps["live-archive"][seg_key(r["at"], r["text"])] = r["speaker"]
names = {}      # sender key (phone or lid) -> first-name source dict
namemap = {}    # private: sender key -> {names: {label: n}, sources: [..]}
for g in GROUPS.values():
    for ts, jr, txt, fm in mdb.execute("select timestamp,sender_jid_row_id,text_data,from_me from message where chat_row_id=? and text_data is not null", (g["chat"],)):
        if fm: continue
        ph = sender_phone(jr)
        if not ph: continue
        for sname, mp in srcmaps.items():
            spk = mp.get(seg_key(iso(ts), txt))
            if spk and not spk.startswith("+") and spk.lower() != "unknown":
                e = namemap.setdefault(ph, {"labels": {}, "sources": set()})
                e["labels"][spk] = e["labels"].get(spk, 0) + 1; e["sources"].add(sname)
# certainty: use a name only if every matched label for that sender has the same first name
def first_name_(n):
    n = re.sub(r"[^\w\s.'-]", " ", n, flags=re.U).strip(); n = re.sub(r"\b\d[\d\s]*\b", " ", n).strip()
    return n.split()[0].capitalize() if n.split() else None
for ph, e in namemap.items():
    fns = {first_name_(l) for l in e["labels"]} - {None}
    if len(fns) == 1: names[ph] = max(e["labels"], key=e["labels"].get)
    else: e["conflict"] = sorted(fns)
manual = json.load(open(f"{WORK}/name-map-manual.json")) if os.path.exists(f"{WORK}/name-map-manual.json") else {}
for jrow, e in manual.items():
    k = sender_phone(int(jrow))
    if k: names[k] = e["name"]; namemap.setdefault(k, {"labels": {}, "sources": set()})["sources"].add("in-chat evidence"); namemap[k]["labels"][e["name"]] = 1
print("senders with a certain name:", len(names), "| conflicts:", sum(1 for e in namemap.values() if e.get("conflict")))
json.dump({k: dict(labels=v["labels"], sources=sorted(v["sources"]), conflict=v.get("conflict")) for k, v in namemap.items()},
          open(f"{WORK}/name-map.json", "w"), ensure_ascii=False, indent=1)

def name_for(phone, from_me):
    if from_me: return "Zeeshan"
    n = names.get(phone)
    if n: return first_name(n) or "a member"
    if phone and not phone.startswith("lid:"):
        r = mdb.execute("select d.display_name from lid_display_name d join jid_map m on m.lid_row_id=d.lid_row_id join jid p on p._id=m.jid_row_id where p.user=?", (phone,)).fetchone()
    else:
        r = None
    if r and r[0] and not re.search(r"\d|∙", r[0]): return first_name(r[0]) or "a member"
    return "a member"

PHONE = re.compile(r"(?<!\d)(?:\+?\s?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
LONGNUM = re.compile(r"@\d{6,}")
def scrub(t):
    if not t: return t
    def mention(m):
        d = m.group(0)[1:]
        n = names.get(d) or names.get(lid2phone.get(d + "@lid", ""), None)
        return "@" + (first_name(n) if n and first_name(n) else "member")
    t = LONGNUM.sub(mention, t)
    t = PHONE.sub("[number removed]", t)
    t = re.sub(r"(?<!\d)\d{10,}(?!\d)", "[number removed]", t)
    return t

os.makedirs(WORK, exist_ok=True)
for key, g in GROUPS.items():
    rows = []
    last = 0
    q = """select m._id,m.timestamp,m.sender_jid_row_id,m.from_me,m.message_type,m.text_data,
           mm.file_path,mm.mime_type,mm.media_caption,mm.file_size
           from message m left join message_media mm on mm.message_row_id=m._id
           where m.chat_row_id=? order by m.timestamp,m._id"""
    for mid, ts, jr, fm, mt, txt, fp, mime, cap, fs in mdb.execute(q, (g["chat"],)):
        if mt in (7, 99, 66, 118, 11, 15, 20) and not txt and not fp:  # system rows etc.
            continue
        ph = sender_phone(jr)
        r = dict(id=f"{key}-{mid}", ts=ts, t=iso(ts), sender=name_for(ph, fm), text=scrub(txt) or "", mtype=mt)
        if fp:
            r["media"] = dict(path=fp, mime=mime, caption=scrub(cap) or "", size=fs)
        if r["text"] or fp:
            rows.append(r)
        last = max(last, ts)
    # tail (after the phone backup ends, to the newest message in the live archive): live archive if present, else the assistant DB; text only
    n_tail = 0
    live = load_live(key)
    tail = [(r["at"], r["speaker"], r["text"]) for r in live] if live else \
        list(adb.execute("select at,speaker,text from segments where source_id=? order by idx", (g["src"],)))
    for at, spk, text in sorted(tail):
        dt = datetime.datetime.fromisoformat(at).replace(tzinfo=IST)
        ms = int(dt.timestamp()*1000)
        if re.match(r"\[(image|video|audio|sticker|document)", text or ""): continue  # placeholders from the live link
        if ms > last:
            if spk.startswith("+"): nm = first_name(names.get(spk[1:], "")) or "a member"
            elif spk.lower() == "unknown": nm = "a member"
            else: nm = first_name(spk) or "a member"
            rows.append(dict(id=f"{key}-s{n_tail}", ts=ms, t=at, sender=nm, text=scrub(text), mtype=0)); n_tail += 1
    with open(f"{WORK}/{key}.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(key, len(rows), "rows,", n_tail, "from the tail")
