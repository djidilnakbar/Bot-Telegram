"""Konfigurasi. Nilai rahasia dibaca dari file .env."""
import logging
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNERS = {int(x) for x in os.getenv("OWNER_IDS", "").split(",") if x.strip()}
TZ = ZoneInfo(os.getenv("TIMEZONE", "Asia/Jakarta"))
DB = ROOT / "data.json"

if not TOKEN or not OWNERS:
    raise SystemExit("Isi BOT_TOKEN dan OWNER_IDS di file .env")

MAX_WARN, WARN_MUTE_MIN = 3, 60
FLOOD_MAX, FLOOD_SEC, FLOOD_MUTE_MIN = 5, 8, 10
DUP_MAX, DUP_SEC = 3, 60
JEDA_HAPUS = 5  # detik sebelum pesan pelanggar dihapus

KATA_PROMO = [
    "promo", "diskon", "open bo", "open order", "jual", "wts", "wtb", "ready stock",
    "pm aja", "dm aja", "japri", "cek bio", "link di bio", "join grup", "join channel",
    "slot", "gacor", "maxwin", "judol", "deposit", "bonus new member", "followers",
    "suntik", "jasa", "murah meriah", "reseller", "dropship", "cuan", "investasi",
    "airdrop", "referral", "kode reff", "pinjol", "vcs",
]

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)  # agar token tidak muncul di log
log = logging.getLogger("bot")
