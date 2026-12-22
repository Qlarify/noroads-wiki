"""Daily step 1: pull the three groups from the live archive on Studio-MAX (the assistant's wiki API, over Tailscale)
into WORK/live-archive.jsonl, and write the messages newer than the last daily run to WORK/new-since-last.jsonl.
Prints one line: how many new messages per group. Exit 2 when the archive cannot be reached."""
import json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from config import WORK, GROUPS

API = os.environ.get("NOROADS_LIVE_API", "http://studio-max:4747/wiki/api/messages")
MARK = f"{WORK}/daily-last-seen.json"
rows = []
try:
    for g in GROUPS.values():
        page = 1
        while True:
            req = urllib.request.Request(f"{API}?id={g['src']}&page={page}", headers={"X-Todo": "1"})
            d = json.load(urllib.request.urlopen(req, timeout=60))
            rows += [{k: m[k] for k in ("group", "idx", "speaker", "at", "text")} for m in d["hits"]]
            if page >= d["pages"]: break
            page += 1
except Exception as e:
    print(f"LIVE ARCHIVE UNREACHABLE: {e}"); sys.exit(2)

rows.sort(key=lambda r: (r["group"], r["idx"]))
tmp = f"{WORK}/live-archive.jsonl.tmp"
with open(tmp, "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
os.replace(tmp, f"{WORK}/live-archive.jsonl")

last = json.load(open(MARK)) if os.path.exists(MARK) else {}
new = [r for r in rows if r["at"] > last.get(r["group"], "")]
with open(f"{WORK}/new-since-last.jsonl", "w") as f:
    for r in new: f.write(json.dumps(r, ensure_ascii=False) + "\n")
counts = {}
for r in new: counts[r["group"]] = counts.get(r["group"], 0) + 1
print("new messages:", json.dumps(counts) if counts else "none")
