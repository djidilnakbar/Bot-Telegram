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
# bot ini khusus satu grup dan satu channel (username publik, tanpa @)
TARGET_GRUP = os.getenv("TARGET_GRUP", "disiniadajob").strip().lstrip("@").lower()
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL", "zzhaaaw").strip().lstrip("@").lower()

if not TOKEN or not OWNERS:
    raise SystemExit("Isi BOT_TOKEN dan OWNER_IDS di file .env")

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)  # agar token tidak muncul di log
log = logging.getLogger("bot")
