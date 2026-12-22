#!/usr/bin/env python3
"""Step 2. Web copies of the organiser's photos and videos into site/media/.
- photos: max 1600 px long side, JPEG q78, EXIF/GPS stripped; 480 px thumbnail
- videos: 720p H.264 + AAC, faststart, each under 24 MB, metadata stripped; poster frame
- skipped: stickers, animated gifs, files under 20 KB, exact duplicates (sha256), sale posts,
  anything not sent by the organiser or the archive owner (members' own photos wait for consent)
- re-runnable: a file already converted is skipped; files not yet copied from the phone are
  counted as 'pending' and picked up on the next run.
Writes WORK/media-manifest.json (raw, not committed) and site/media/ (the web copies)."""
import json, os, sys, hashlib, subprocess, re, shutil
sys.path.insert(0, os.path.dirname(__file__))
from config import *
from PIL import Image, ImageOps

OUT = f"{SITE}/media"
os.makedirs(f"{OUT}/img", exist_ok=True); os.makedirs(f"{OUT}/thumb", exist_ok=True); os.makedirs(f"{OUT}/vid", exist_ok=True)
MANIFEST = f"{WORK}/media-manifest.json"
man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
OK_SENDERS = {"Arvind", "Zeeshan"}
SALE = re.compile(r"for sale|sale alert|\bselling\b|asking|expected price|₹|\brs\.? ?\d|contact|\bdm\b|price", re.I)
stats = dict(converted_photos=0, converted_videos=0, skipped_sticker=0, skipped_gif=0, skipped_small=0,
             skipped_duplicate=0, skipped_sale=0, skipped_member=0, skipped_document=0, pending_not_copied=0,
             already_done=0, failed=0)

TR = str.maketrans('0123456789', 'ghijklmnop')  # file names without digit runs
def fn(h): return h[:16].translate(TR)

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def photo(src, h):
    dst = f"{OUT}/img/{fn(h)}.jpg"; th = f"{OUT}/thumb/{fn(h)}.jpg"
    if os.path.exists(dst) and os.path.exists(th): return dst, True
    im = Image.open(src); im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB",): im = im.convert("RGB")
    im.thumbnail((1600, 1600), Image.LANCZOS)
    im.save(dst, "JPEG", quality=78, optimize=True, progressive=True)  # no exif passed => stripped
    t = im.copy(); t.thumbnail((480, 480), Image.LANCZOS); t.save(th, "JPEG", quality=72, optimize=True)
    return dst, False

def video(src, h):
    dst = f"{OUT}/vid/{fn(h)}.mp4"; poster = f"{OUT}/vid/{fn(h)}.jpg"
    if os.path.exists(dst) and os.path.exists(poster): return dst, True
    def run(crf, maxrate=None):
        cmd = [FFMPEG, "-y", "-v", "error", "-i", src, "-map_metadata", "-1", "-vf", "scale=-2:'min(720,ih)'",
               "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart"]
        if maxrate: cmd += ["-maxrate", maxrate, "-bufsize", "2M"]
        cmd += [dst + ".tmp.mp4"]
        subprocess.run(cmd, check=True)
    run(28)
    if os.path.getsize(dst + ".tmp.mp4") > 24 * 1024 * 1024:
        dur = float(subprocess.run([FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error", "-show_entries", "format=duration",
                                    "-of", "default=nw=1:nk=1", src], capture_output=True, text=True).stdout or 60)
        vb = max(150, int(22 * 8 * 1024 / max(dur, 1)) - 110)  # kbit/s so that total < ~22 MB
        run(30, f"{vb}k")
    os.replace(dst + ".tmp.mp4", dst)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", "1", "-i", dst, "-frames:v", "1", "-vf", "scale=480:-2", poster], check=False)
    if not os.path.exists(poster):
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", dst, "-frames:v", "1", "-vf", "scale=480:-2", poster], check=False)
    return dst, False

seen = {k: v for k, v in man.items()}
byhash = {v["hash"]: k for k, v in man.items() if v.get("hash")}
for key in GROUPS:
    for line in open(f"{WORK}/{key}.jsonl"):
        r = json.loads(line); m = r.get("media")
        if not m: continue
        mid = r["id"]; path = m["path"]; mime = m.get("mime") or ""
        if mid in man and man[mid].get("status") in ("done", "skipped"):
            stats["already_done"] += 1; continue
        low = path.lower()
        if "stickers" in low: stats["skipped_sticker"] += 1; man[mid] = dict(status="skipped", why="sticker"); continue
        if "animated gifs" in low: stats["skipped_gif"] += 1; man[mid] = dict(status="skipped", why="gif"); continue
        if mime.startswith("application") or "documents" in low: stats["skipped_document"] += 1; man[mid] = dict(status="skipped", why="document"); continue
        if r["sender"] not in OK_SENDERS: stats["skipped_member"] += 1; man[mid] = dict(status="skipped", why="member"); continue
        if SALE.search((r.get("text") or "") + " " + (m.get("caption") or "")):
            stats["skipped_sale"] += 1; man[mid] = dict(status="skipped", why="sale"); continue
        src = f"{MEDIA_SRC}/{path}"
        if not os.path.exists(src): stats["pending_not_copied"] += 1; man[mid] = dict(status="pending"); continue
        if os.path.getsize(src) < 20 * 1024: stats["skipped_small"] += 1; man[mid] = dict(status="skipped", why="small"); continue
        h = sha(src)
        if h in byhash and byhash[h] != mid:
            stats["skipped_duplicate"] += 1; man[mid] = dict(status="skipped", why="duplicate", of=byhash[h]); continue
        try:
            if mime.startswith("video"):
                _, was = video(src, h); kind = "video"
            else:
                _, was = photo(src, h); kind = "photo"
        except Exception as e:
            stats["failed"] += 1; man[mid] = dict(status="failed", why=str(e)[:120]); print("FAIL", path, e); continue
        stats["converted_videos" if kind == "video" else "converted_photos"] += 1
        man[mid] = dict(status="done", kind=kind, hash=h, file=fn(h), t=r["t"], group=key, caption=m.get("caption") or "")
        byhash[h] = mid
        json.dump(man, open(MANIFEST, "w"))
json.dump(man, open(MANIFEST, "w"))
print(json.dumps(stats, indent=1))
