#!/bin/bash
# Daily step A (no AI): fresh messages, fresh backup, any new photos/videos from the phone, then extract.
# Prints a short report; the daily session reads it, writes the content, then runs build/daily_publish.sh.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd); A=/Users/zeeshan/Projects/digitinize-assistant
W=$A/data/noroads-site-work; B=$A/data/whatsapp-backup-2212; IP=100.110.86.85
DROP="/Users/zeeshan/Digitinize Creative Dropbox/Zeeshan S/Call Recordings/msgstore.db.crypt15"
cd "$ROOT" || exit 1
git pull -q --ff-only 2>/dev/null
python3 build/fetch_live.py || exit 2

# 2. a newer WhatsApp backup in Dropbox -> copy and decrypt (it is a superset; same message ids)
if [ -f "$DROP" ] && [ "$DROP" -nt "$B/msgstore.db.crypt15" ]; then
  cp "$DROP" "$B/msgstore.db.crypt15.new" && mv "$B/msgstore.db.crypt15.new" "$B/msgstore.db.crypt15" && chmod 600 "$B/msgstore.db.crypt15"
  printf 'import { decryptBackup } from "%s/src/whatsapp/decrypt.ts";\nawait decryptBackup("%s/msgstore.db.crypt15", "%s/data/whatsapp-backup/wa-backup.key", "%s");\n' "$A" "$B" "$A" "$B" > "$W/decrypt-daily.mts"
  (cd "$A" && npx tsx "$W/decrypt-daily.mts" >/dev/null 2>&1) && echo "backup: refreshed from Dropbox ($(date -r "$DROP" '+%d %b %H:%M'))" || echo "backup: DECRYPT FAILED"
else echo "backup: no newer file in Dropbox (have $(date -r "$B/msgstore.db.crypt15" '+%d %b %H:%M'))"; fi

# 3. media files the backup names for the three groups that are not on disk yet
sqlite3 -readonly "$B/msgstore.db" "SELECT DISTINCT mm.file_path FROM message m JOIN message_media mm ON mm.message_row_id=m._id WHERE m.chat_row_id IN (10729,14992,17939) AND m.timestamp >= strftime('%s','2026-10-13')*1000 AND mm.file_path<>'' AND mm.mime_type NOT LIKE 'application/%';" \
  | sort -u | while IFS= read -r p; do [ -s "$A/data/noroads-media/$p" ] || echo "$p"; done > "$W/daily-to-copy.txt"
N=$(wc -l < "$W/daily-to-copy.txt" | tr -d ' ')
if [ "$N" -gt 0 ]; then
  dev=$(adb devices 2>/dev/null | awk -v ip="$IP" '$1 ~ ip && $2=="device" {print $1; exit}')
  if [ -z "$dev" ] && ping -c1 -t3 $IP >/dev/null 2>&1; then
    port=$(for p in $(seq 30000 50000); do echo $p; done | xargs -P 300 -n 1 nc -zv -G1 $IP 2>&1 | grep succeeded | grep -o 'port [0-9]*' | head -1 | awk '{print $2}')
    [ -n "$port" ] && (cd "$A" && bash tools/phone.sh connect $IP:$port >/dev/null 2>&1) && sleep 2
    dev=$(adb devices 2>/dev/null | awk -v ip="$IP" '$1 ~ ip && $2=="device" {print $1; exit}')
  fi
  if [ -n "$dev" ]; then
    while IFS= read -r p; do
      [ "$(adb -s "$dev" get-state 2>/dev/null)" = device ] || break
      mkdir -p "$A/data/noroads-media/$(dirname "$p")"
      (cd "$A" && bash tools/phone.sh pull "/sdcard/Android/media/com.whatsapp/WhatsApp/$p" "data/noroads-media/$p.part" >/dev/null 2>&1) && mv "$A/data/noroads-media/$p.part" "$A/data/noroads-media/$p"
    done < "$W/daily-to-copy.txt"
  fi
  L=0; while IFS= read -r p; do [ -s "$A/data/noroads-media/$p" ] || L=$((L+1)); done < "$W/daily-to-copy.txt"
  echo "media: $N new files named by the backup, $((N-L)) copied from the phone, $L waiting (phone wireless debugging off)"
else echo "media: nothing new to copy"; fi

python3 build/extract.py >/dev/null && echo "extract: ok" || { echo "extract: FAILED"; exit 3; }
