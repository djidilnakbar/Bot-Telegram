"""Kendali grup dari chat pribadi: perintah grup diteruskan ke grup khusus bot ini."""
import json
from types import SimpleNamespace

from app.config import ROOT

BERKAS = ROOT / "grup.json"
try:
    simpanan = json.loads(BERKAS.read_text("utf-8"))
except (OSError, ValueError):
    simpanan = {}
simpanan.setdefault("grup", {})   # id grup -> nama (hanya grup target)

HANYA_DI_GRUP = ("pin", "purge", "hapussemua")  # butuh pesan atau konfirmasi di grup
BUTUH_POSISI = ("hapus", "hapususer")           # butuh nomor pesan terakhir di grup
PAKAI_BALASAN = ("pengumuman", "simpan")        # pesan yang dibalas hanya sumber teks


def simpan():
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(simpanan, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(BERKAS)


def atur(cid, nama):
    """Simpan grup target; grup lain dari versi lama ikut dibersihkan."""
    if simpanan["grup"] != {str(cid): nama}:
        simpanan["grup"] = {str(cid): nama}
        simpan()


def aktif(uid=None):
    return next((int(c) for c in simpanan["grup"]), None)


def label(cid):
    return simpanan["grup"][cid]


class Pesan:
    def __init__(self, asli):
        self._asli = asli

    def __getattr__(self, atribut):
        return getattr(self._asli, atribut)


async def alihkan(update, ctx, cmd, cid):
    """Buat update yang bekerja pada grup; balasan bot tetap masuk ke chat pribadi."""
    grup = await ctx.bot.get_chat(cid)
    msg = update.effective_message
    if not hasattr(msg, "dari_isian"):
        msg = Pesan(msg)
    if cmd not in PAKAI_BALASAN:
        msg.reply_to_message = None  # pesan pribadi tidak boleh dianggap pesan grup
    if cmd in BUTUH_POSISI:
        tanda = await ctx.bot.send_message(cid, "⏳", disable_notification=True)
        msg.message_id, msg.chat_id, msg.chat = tanda.message_id, cid, grup
    return SimpleNamespace(effective_message=msg, effective_user=update.effective_user,
                           effective_chat=grup, callback_query=None)
