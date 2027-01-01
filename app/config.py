"""Konfigurasi. Nilai rahasia dibaca dari file .env."""
import logging
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from app.validasi import KODE_KONFIG, baca_owner, token_sah

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNERS = baca_owner(os.getenv("OWNER_IDS", ""))
TZ = ZoneInfo(os.getenv("TIMEZONE", "Asia/Jakarta"))
DB = ROOT / "data.json"

if not token_sah(TOKEN) or not OWNERS:
    print("Konfigurasi belum benar: BOT_TOKEN atau OWNER_IDS di .env.\n"
          "Jalankan: python atur.py", file=sys.stderr)
    raise SystemExit(KODE_KONFIG)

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
