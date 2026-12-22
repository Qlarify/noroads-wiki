#!/usr/bin/env python3
"""Writes WORK/coverage-log.json: per group, messages in the extract vs messages that went through
the reading pass, and items extracted per category. No message text is written."""
import json, os, sys, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from config import *
out = {"note": "Reading pass = every line of the dump (date, hour, sender, text up to 700 chars). Messages under 14 characters from non-organiser senders were screened by program, not read by hand. Long posts over 700 characters were read in full where they carried places, rules or prices (keyword scan for the travelogues).", "groups": {}}
for key in GROUPS:
    rows = [json.loads(l) for l in open(f"{WORK}/{key}.jsonl")]
    short = sum(1 for r in rows if len(r["text"].replace("\n", " ")) < 14 and r["sender"] != "Arvind" and not (r.get("media") and r["media"].get("caption")))
    media_only = sum(1 for r in rows if not r["text"] and r.get("media"))
    longp = sum(1 for r in rows if len(r["text"]) > 700)
    out["groups"][key] = dict(total_messages=len(rows), in_reading_pass=len(rows) - short, screened_short=short,
                              media_only_rows=media_only, long_posts_over_700=longp,
                              first=rows[0]["t"][:10], last=rows[-1]["t"][:10])
places = [json.loads(l) for l in open(f"{CONTENT}/places.jsonl") if l.strip()]
out["place_items_by_category"] = collections.Counter(p["cat"] for p in places)
out["place_items_total"] = len(places)
out["events"] = sum(1 for l in open(f"{CONTENT}/events.jsonl") if l.strip())
json.dump(out, open(f"{WORK}/coverage-log.json", "w"), indent=1)
print(json.dumps(out, indent=1))
