"""Kendali grup dari chat pribadi: pilih grup, lalu jalankan perintahnya dari sana."""
import json
from types import SimpleNamespace

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS, ROOT
from app.database import data

BERKAS = ROOT / "grup.json"
try:
    simpanan = json.loads(BERKAS.read_text("utf-8"))
except (OSError, ValueError):
    simpanan = {}
simpanan.setdefault("grup", {})   # id grup -> nama
simpanan.setdefault("aktif", {})  # id owner -> id grup

HANYA_DI_GRUP = ("pin", "purge", "hapussemua")  # butuh pesan atau konfirmasi di grup
BUTUH_POSISI = ("hapus", "hapususer")           # butuh nomor pesan terakhir di grup
PAKAI_BALASAN = ("pengumuman", "simpan")        # pesan yang dibalas hanya sumber teks


def simpan():
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(simpanan, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(BERKAS)


def daftarkan(chat):
    if chat.type in ("group", "supergroup") and simpanan["grup"].get(str(chat.id)) != chat.title:
        simpanan["grup"][str(chat.id)] = chat.title
        simpan()


def aktif(uid):
    cid = str(simpanan["aktif"].get(str(uid)))
    if cid in simpanan["grup"]:
        return int(cid)
    return int(next(iter(simpanan["grup"]))) if len(simpanan["grup"]) == 1 else None


def tombol(uid):
    pilih = aktif(uid)
    return InlineKeyboardMarkup(
        [[Btn(("✅ " if int(c) == pilih else "👥 ") + t, callback_data=f"g:{c}")]
         for c, t in simpanan["grup"].items()])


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


async def daftar_grup(ctx):
    """Lengkapi daftar dengan grup lama yang sudah tersimpan di data.json."""
    for cid in [c for c in data if c.startswith("-") and c not in simpanan["grup"]]:
        try:
            daftarkan(await ctx.bot.get_chat(int(cid)))
        except TelegramError:
            pass  # bot sudah keluar dari grup itu


async def klik_grup(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    cid = q.data[2:]
    if cid not in simpanan["grup"]:
        return await q.answer("Grup tidak ditemukan. Kirim /grup lagi.", show_alert=True)
    simpanan["aktif"][str(q.from_user.id)] = int(cid)
    simpan()
    await q.answer(f"✅ Grup aktif: {simpanan['grup'][cid]}"[:200])
    try:
        await q.edit_message_reply_markup(tombol(q.from_user.id))
    except TelegramError:
        pass  # pilihan tidak berubah
