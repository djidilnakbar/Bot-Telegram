"""Satu ketukan = satu aksi: cegah tombol, perintah, dan bot berjalan ganda."""
import hashlib
import time
from pathlib import Path

from telegram.error import TelegramError

JEDA = 2.0  # detik; ketukan atau perintah yang sama dalam jeda ini diabaikan
_selesai = {}


def baru_saja(kunci):
    return time.monotonic() - _selesai.get(kunci, -JEDA) < JEDA


def catat(kunci):
    sekarang = time.monotonic()
    for k in [k for k, t in _selesai.items() if sekarang - t >= JEDA]:
        del _selesai[k]
    _selesai[kunci] = sekarang


def sekali(fungsi):
    """Pembungkus tombol. Jeda dihitung sejak aksi SELESAI, karena ketukan kedua
    mengantre sampai aksi pertama beres."""
    async def jalan(update, ctx):
        q = update.callback_query
        pesan = q.message.message_id if q.message else q.inline_message_id
        kunci = ("tombol", q.from_user.id, pesan, q.data)
        if baru_saja(kunci):
            try:
                await q.answer()  # hentikan putaran loading pada tombol
            except TelegramError:
                pass
            return
        try:
            await fungsi(update, ctx)
        finally:
            # tombol lain di pesan yang sama boleh ditekan lagi, agar on/off bisa bolak-balik
            for k in [k for k in _selesai if k[:3] == kunci[:3]]:
                del _selesai[k]
            catat(kunci)
    return jalan


def kunci_tunggal(token):
    """Pastikan hanya satu proses bot per token di perangkat ini."""
    try:
        import fcntl
    except ImportError:  # Windows
        return None
    nama = ".bot-" + hashlib.sha256(token.encode()).hexdigest()[:12] + ".lock"
    berkas = open(Path.home() / nama, "w")
    try:
        fcntl.flock(berkas, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise SystemExit("Bot sudah berjalan di sesi lain. Matikan dulu: pkill -f run.sh; pkill -f main.py")
    return berkas  # harus tetap terbuka selama bot hidup
