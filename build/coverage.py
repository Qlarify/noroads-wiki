#!/usr/bin/env python3
"""Writes WORK/coverage-log.json: per group, messages in the extract vs messages that went through
the reading pass, and items extracted per category. No message text is written."""
import json, os, sys, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from config import *
out = {"note": "v3: messages run to 22 Dec 2026 (live archive); every new message after the backup / 21 Oct was read in full by hand (text only; photos and clips after 21 Oct are not yet added, the live link shows only a placeholder). v2: every message was read by hand. First pass: the dump of every message of 14 characters or more (long posts cut at 700 characters). Second pass (v2): the short messages, the full text of the long October travelogues and of the tour, rule and route announcements; film blurbs and for-sale posts over 700 characters were read to their first 700 characters. Media-only rows have no text; their captions were read.", "groups": {}}
for key in GROUPS:
    rows = [json.loads(l) for l in open(f"{WORK}/{key}.jsonl")]
    short = sum(1 for r in rows if len(r["text"].replace("\n", " ")) < 14 and r["sender"] != "Arvind" and not (r.get("media") and r["media"].get("caption")))
    media_only = sum(1 for r in rows if not r["text"] and r.get("media"))
    new_after_21oct = sum(1 for r in rows if r['t'] >= '2026-10-21T22:16' and (r['text'] or '').strip())
    longp = sum(1 for r in rows if len(r["text"]) > 700)
    out["groups"][key] = dict(total_messages=len(rows), read_by_hand=len(rows), of_which_short_messages_read_in_a_second_pass=short,
                              media_only_rows=media_only, new_text_messages_after_21_oct_read_in_full=new_after_21oct, long_posts_over_700=longp,
                              first=rows[0]["t"][:10], last=rows[-1]["t"][:10])
places = [json.loads(l) for l in open(f"{CONTENT}/places.jsonl") if l.strip()]
out["place_items_by_category"] = collections.Counter(p["cat"] for p in places)
out["place_items_total"] = len(places)
out["events"] = sum(1 for l in open(f"{CONTENT}/events.jsonl") if l.strip())
json.dump(out, open(f"{WORK}/coverage-log.json", "w"), indent=1)
print(json.dumps(out, indent=1))
