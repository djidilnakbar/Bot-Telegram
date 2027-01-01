"""Beranda dan daftar semua menu."""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS
from app.panduan import KATEGORI, PANDUAN
from app.utils import balas, bantuan, kartu, owner, ringkas

TOMBOL = InlineKeyboardMarkup([
    [Btn("🛡 Keamanan", callback_data="m:aman"), Btn("⏰ Grup", callback_data="m:grup")],
    [Btn("🔨 Moderasi", callback_data="m:mod"), Btn("🧰 Alat", callback_data="m:alat")],
    [Btn("📋 Semua Menu", callback_data="m:semua")],
    [Btn("🏠 Beranda", callback_data="m:beranda")],
])


def halaman(kunci):
    if kunci in KATEGORI:
        judul, daftar = KATEGORI[kunci]
        return kartu(judul, *map(ringkas, daftar), "ℹ️ Cara pakai: <code>/bantuan mute</code>")
    if kunci == "semua":
        bagian = [f"<b>【 {judul} 】</b>\n\n" + "\n\n".join(map(ringkas, daftar))
                  for judul, daftar in KATEGORI.values()]
        return kartu("📋 SEMUA MENU", *bagian, "ℹ️ Cara pakai: <code>/bantuan mute</code>")
    return kartu("🤖 BERANDA", "Selamat datang di bot moderasi grup.",
                 "Pilih kategori, atau tekan <b>Semua Menu</b>.")


@owner
async def menu(update, ctx):
    await update.effective_chat.send_message(halaman("beranda"), reply_markup=TOMBOL)


@owner
async def cara(update, ctx):
    cmd = ctx.args[0].lstrip("/").lower() if ctx.args else ""
    if cmd in PANDUAN:
        return await bantuan(update, cmd)
    await balas(update, "ℹ️ CARA PAKAI", "Contoh: <code>/bantuan mute</code>")


async def klik_menu(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("Akses ditolak.", show_alert=True)
    await q.answer()
    try:
        await q.edit_message_text(halaman(q.data[2:]), reply_markup=TOMBOL)
    except TelegramError:
        pass  # halaman sama ditekan dua kali
