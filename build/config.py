"""Shared paths. Everything raw stays in WORK (gitignored in the assistant repo)."""
import os
ASSIST = os.environ.get("NOROADS_ASSIST", "/Users/zeeshan/Projects/digitinize-assistant")
MSGSTORE = f"{ASSIST}/data/whatsapp-backup-2212/msgstore.db"  # decrypted backup of 22 Dec 2026 (a superset of the 13 Oct one; same ids)
ASSISTDB = f"{ASSIST}/data/assistant.db"
MEDIA_SRC = f"{ASSIST}/data/noroads-media"
WORK = f"{ASSIST}/data/noroads-site-work"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = f"{ROOT}/site"
CONTENT = f"{ROOT}/content"
FFMPEG = "/opt/homebrew/bin/ffmpeg"
GROUPS = {
    "innercircle": dict(chat=10729, src="wa:120363027959145775@g.us", title="Inner Circle"),
    "academy": dict(chat=17939, src="wa:120363428069379381@g.us", title="Academy"),
    "updates": dict(chat=14992, src="wa:120363425215868218@g.us", title="Updates"),
}
