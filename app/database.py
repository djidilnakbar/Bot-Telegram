"""Penyimpanan data grup (JSON)."""
import json

from app.config import DB

data = json.loads(DB.read_text("utf-8")) if DB.exists() else {}


def save():
    tmp = DB.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(DB)


def grup(chat_id):
    g = data.setdefault(str(chat_id), {
        "sambut": True, "catatan": {},
        "jadwal": None, "jadwal_state": None, "izin": None,
    })
    return g
