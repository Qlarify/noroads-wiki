#!/usr/bin/env python3
"""Pulls the live archive's messages (speaker = WhatsApp display name) for the three groups into the work folder.
Read-only GET calls on the Studio-MAX archive over Tailscale. Output stays in WORK (gitignored)."""
import json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from config import *
BASE = os.environ.get("ARCHIVE", "http://studio-max:4747")
for key, g in GROUPS.items():
    rows, page = [], 1
    while True:
        req = urllib.request.Request(f"{BASE}/wiki/api/messages?id={g['src']}&page={page}", headers={"X-Todo": "1"})
        d = json.load(urllib.request.urlopen(req, timeout=30))
        rows += d["hits"]
        if page >= d["pages"]: break
        page += 1
    with open(f"{WORK}/live-{key}.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(dict(at=r["at"], speaker=r["speaker"], text=r["text"]), ensure_ascii=False) + "\n")
    print(key, len(rows))
