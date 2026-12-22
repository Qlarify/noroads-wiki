#!/bin/bash
# Copy a list of WhatsApp media paths (one per line, as in msgstore message_media.file_path) from his phone over Tailscale adb. Usage: phone_copy.sh LIST DEST_DIR [HOURS]. Finds the wireless-debugging port itself; no rm.
cd /Users/zeeshan/Projects/digitinize-assistant || exit 1
S=$(dirname "$0"); LIST=${1:?list}; DEST=${2:?dest}; HOURS=${3:-3}
IP=100.110.86.85
end=$(( $(date +%s) + HOURS*3600 ))
left() { n=0; while IFS= read -r p; do [ -s "$DEST/$p" ] || n=$((n+1)); done < "$LIST"; echo $n; }
findport() { for p in $(seq 30000 50000); do echo $p; done | xargs -P 300 -n 1 nc -zv -G1 $IP 2>&1 | grep succeeded | grep -o 'port [0-9]*' | head -1 | awk '{print $2}'; }
while [ "$(date +%s)" -lt $end ] && [ "$(left)" -gt 0 ]; do
  dev=$(adb devices | awk -v ip="$IP" '$1 ~ ip && $2=="device" {print $1; exit}')
  if [ -z "$dev" ]; then
    port=$(findport)
    [ -n "$port" ] && bash tools/phone.sh connect $IP:$port >/dev/null 2>&1 && sleep 2
    dev=$(adb devices | awk -v ip="$IP" '$1 ~ ip && $2=="device" {print $1; exit}')
    if [ -z "$dev" ]; then sleep 20; continue; fi
    echo "$(date +%H:%M:%S) connected $dev"
  fi
  while IFS= read -r p; do
    [ -s "$DEST/$p" ] && continue
    [ "$(adb -s "$dev" get-state 2>/dev/null)" = device ] || { echo "$(date +%H:%M:%S) offline"; break; }
    mkdir -p "$DEST/$(dirname "$p")"
    bash tools/phone.sh pull "/sdcard/Android/media/com.whatsapp/WhatsApp/$p" "$DEST/$p.part" >/dev/null 2>&1 \
      && mv "$DEST/$p.part" "$DEST/$p"
  done < "$LIST"
done
echo "$(date +%H:%M:%S) left: $(left) of $(wc -l < "$LIST")"
