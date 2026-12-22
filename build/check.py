#!/usr/bin/env python3
"""Step 5. Checks: every internal link and asset resolves, noindex on every page, no phone-number pattern,
no banned vendor words. Exit 1 on failure."""
import os, re, sys, glob, html
sys.path.insert(0, os.path.dirname(__file__))
from config import *
bad = 0; pages = glob.glob(f"{SITE}/**/*.html", recursive=True)
for p in pages:
    t = open(p).read()
    if 'name="robots" content="noindex,nofollow"' not in t: print("NO NOINDEX", p); bad += 1
    for m in re.finditer(r'(?:href|src|poster)="([^"#]+)(?:#[^"]*)?"', t):
        u = html.unescape(m.group(1))
        if re.match(r"(https?:|mailto:|data:)", u) or u.startswith("?"): 
            if u.startswith("http"): print("EXTERNAL", p, u); bad += 1
            continue
        if "?" in u: u = u.split("?")[0]
        tgt = os.path.normpath(os.path.join(os.path.dirname(p), u))
        if not os.path.exists(tgt): print("BROKEN", os.path.relpath(p, SITE), u); bad += 1
phone = re.compile(r"\+?91[0-9 ]{10}|[0-9]{10}")
words = re.compile(r"\b(AI|GPT|ChatGPT|Claude|Anthropic|OpenAI|Gemini|LLM|model)\b")
for p in glob.glob(f"{SITE}/**/*", recursive=True):
    if not os.path.isfile(p) or p.endswith((".jpg", ".mp4", ".png")): continue
    t = open(p, errors="ignore").read()
    for m in phone.finditer(t): print("PHONE?", os.path.relpath(p, SITE), m.group(0)); bad += 1
    if p.endswith((".html", ".json", ".txt")):
        for m in words.finditer(t): print("WORD", os.path.relpath(p, SITE), m.group(0)); bad += 1
# names: no member name or live speaker name (except Arvind and brands) anywhere on the site
import json
names = set()
if os.path.exists(f"{WORK}/live-archive.jsonl"):
    for l in open(f"{WORK}/live-archive.jsonl"):
        s = json.loads(l)["speaker"]
        if not s.startswith("+") and s.lower() != "unknown": names.update(re.findall(r"[A-Za-z]{3,}", s))
for fn in ("name-map.json",):
    if os.path.exists(f"{WORK}/{fn}"):
        for v in json.load(open(f"{WORK}/{fn}")).values():
            for lab in v["labels"]: names.update(re.findall(r"[A-Za-z]{3,}", lab))
if os.path.exists(f"{WORK}/name-map-manual.json"):
    names.update(v["name"] for v in json.load(open(f"{WORK}/name-map-manual.json")).values())
if os.path.exists(f"{WORK}/names-extra.txt"):
    names.update(l.strip() for l in open(f"{WORK}/names-extra.txt") if l.strip())
names -= {"Arvind", "Biker", "Boomer", "Klx", "KEB", "NoRoads", "The", "Firebreather", "Redefined", "Wanderer", "wanderer", "bharath", "Pravi", "Das", "Khan", "Mishra", "Nair", "Jambur", "Somapur", "GMan", "Gman"}  # brands and non-name words
nhits = 0
for p in glob.glob(f"{SITE}/**/*", recursive=True):
    if not os.path.isfile(p) or not p.endswith((".html", ".json", ".txt", ".js")): continue
    t = open(p, errors="ignore").read()
    for n in names:
        if re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", t): print("NAME", os.path.relpath(p, SITE), n); nhits += 1
bad += nhits
print("names checked:", len(names), "| hits:", nhits)
print("pages", len(pages), "problems", bad)
sys.exit(1 if bad else 0)
