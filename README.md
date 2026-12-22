# NOROADS Field Notes (version 1)

A static wiki for riders, written from three NOROADS WhatsApp groups (Inner Circle, Updates, Academy), messages to 21 Oct 2026.
Not published. No remote. The site is open (no login) for now; every page asks search engines not to list it.

## Rebuild
Raw message extracts and the media manifest stay outside this repo, in
`/Users/zeeshan/Projects/digitinize-assistant/data/noroads-site-work/` (gitignored there). Never commit them.

    python3 build/extract.py      # 1. clean JSONL per group into the work folder (phone numbers removed)
    python3 build/media.py        # 2. web copies of photos/videos into site/media/ (skips what is already converted)
    python3 build/build_site.py   # 3. generate site/ from content/ + media manifest
    python3 build/coverage.py     # 4. coverage log (messages read vs total, items per category) in the work folder
    python3 build/check.py        # 5. links, noindex, phone-number and banned-word checks
    cd .. && python3 -m http.server   # then open http://localhost:8000/noroads-wiki/site/

Needs Python 3 with Pillow, and ffmpeg at /opt/homebrew/bin/ffmpeg. Paths are in `build/config.py`.
Re-run steps 2 to 5 when more files arrive from the phone copy: converted files are skipped, pending ones picked up.

## Content
- `content/pages/*.md`: wiki pages (front matter: title, section, summary, best, hazards, dates, keywords, verified).
  `[[slug|text]]` links to another page; `[[places-slug]]` links to a place region page.
- `content/places.jsonl`: Places guide items (region, category Eat/Stay/Fuel/Mechanics/Gear shops/Roads & tips, who, date, summary).
- `content/events.jsonl`: timeline events.
Facts come only from the chats and are cited to a date. Edit these files, then run step 3.

## Rules baked into the build
- No phone numbers anywhere; people appear by first name, or "a member".
- Photos: max 1600 px, EXIF/GPS stripped. Videos: 720p H.264, under 24 MB. Stickers, gifs, files under 20 KB, duplicates, for-sale posts skipped.
- Only the organisers' photos and clips go on the site; members' own media wait for each rider's ok.
- GitHub Pages ready: relative links, `.nojekyll`, works under `/noroads-wiki/`. Keep the published size under 1 GB.
