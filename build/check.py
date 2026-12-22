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
print("pages", len(pages), "problems", bad)
sys.exit(1 if bad else 0)
