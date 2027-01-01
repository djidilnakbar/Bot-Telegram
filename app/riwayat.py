"""Catatan ID pesan 48 jam terakhir, dipakai oleh fitur hapus pesan.

Hanya menyimpan ID pesan, ID pengirim, waktu, topik, dan album.
Isi pesan tidak pernah disimpan.
"""
import json
import time

from app.config import ROOT, log

BERKAS = ROOT / "riwayat.json"
UMUR = 48 * 3600   # batas Telegram untuk menghapus pesan
MAKS = 20000       # batas catatan per grup

_data = {}         # chat_id -> {message_id: [pengirim, waktu, topik, album]}
_berubah = False


def muat():
    if not BERKAS.exists():
        return
    try:
        mentah = json.loads(BERKAS.read_text("utf-8"))
        _data.update({int(c): {int(i): v for i, v in isi.items()} for c, isi in mentah.items()})
    except (ValueError, AttributeError) as e:  # file rusak tidak boleh menghentikan bot
        log.warning("riwayat.json diabaikan: %s", e)


def simpan():
    global _berubah
    if not _berubah:
        return
    batas = time.time() - UMUR
    for isi in _data.values():
        for i in [i for i, v in isi.items() if v[1] < batas]:
            del isi[i]
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(_data), "utf-8")
    tmp.replace(BERKAS)
    _berubah = False


def topik(msg):
    """ID topik pada grup forum, None untuk grup biasa."""
    return msg.message_thread_id if msg.is_topic_message else None


def catat(msg):
    global _berubah
    pengirim = msg.sender_chat or msg.from_user
    isi = _data.setdefault(msg.chat_id, {})
    isi[msg.message_id] = [pengirim.id if pengirim else 0, msg.date.timestamp(),
                           topik(msg), msg.media_group_id]
    if len(isi) > MAKS:
        del isi[min(isi)]
    _berubah = True


def daftar(chat_id):
    """Pesan yang masih bisa dihapus: {message_id: [pengirim, waktu, topik, album]}."""
    batas = time.time() - UMUR
    return {i: v for i, v in _data.get(chat_id, {}).items() if v[1] >= batas}


def buang(chat_id, ids):
    global _berubah
    isi = _data.get(chat_id, {})
    for i in ids:
        if isi.pop(i, None):
            _berubah = True


muat()
