#!/bin/bash
# Daily step B (no AI): convert media, build, check, publish to GitHub Pages, verify, move the last-seen mark.
# Publishes NOTHING when a check fails.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd); W=/Users/zeeshan/Projects/digitinize-assistant/data/noroads-site-work
cd "$ROOT" || exit 1
python3 build/media.py >/dev/null || { echo "media.py FAILED"; exit 3; }
python3 build/build_site.py >/dev/null || { echo "build FAILED"; exit 3; }
python3 build/coverage.py >/dev/null
OUT=$(python3 build/check.py 2>&1); echo "$OUT" | tail -2
echo "$OUT" | grep -q "hits: 0" && echo "$OUT" | grep -q "problems 0" || { echo "CHECK FAILED - not published"; exit 4; }
[ -z "$(find site -size +95M)" ] || { echo "a file over 95 MB - not published"; exit 4; }
git add -A build content site
git diff --cached --quiet && { echo "nothing changed - not published"; exit 0; }
git commit -qm "Daily update $(date '+%d %b %Y')" && git push -q origin main || { echo "push FAILED"; exit 5; }
git branch -D gh-pages -q 2>/dev/null; git subtree split --prefix site -b gh-pages -q >/dev/null 2>&1 && git push -qf origin gh-pages || { echo "gh-pages push FAILED"; exit 5; }
sleep 20; s=""; for i in $(seq 1 30); do s=$(gh api repos/Qlarify/noroads-wiki/pages/builds/latest --jq .status 2>/dev/null); [ "$s" = built ] && break; sleep 15; done
code=$(curl -s -o /dev/null -w "%{http_code}" https://qlarify.github.io/noroads-wiki/)
echo "published: Pages $s, home $code"
python3 - <<PY
import json
last={}
for l in open("$W/live-archive.jsonl"):
    r=json.loads(l); last[r["group"]]=max(last.get(r["group"],""),r["at"])
json.dump(last,open("$W/daily-last-seen.json","w"))
PY
echo "$(date '+%Y-%m-%d %H:%M') published, Pages $s, home $code" >> "$W/daily-log.txt"
