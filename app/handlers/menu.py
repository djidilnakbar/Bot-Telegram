"""Beranda dan daftar semua menu."""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS
from app.panduan import KATEGORI
from app.utils import blok, kartu, owner

TOMBOL = InlineKeyboardMarkup([
    [Btn("🛡 Keamanan", callback_data="m:aman"), Btn("⏰ Grup", callback_data="m:grup")],
    [Btn("🔨 Moderasi", callback_data="m:mod"), Btn("🧰 Alat", callback_data="m:alat")],
    [Btn("🗑 Hapus Pesan", callback_data="m:bersih"), Btn("📋 Semua Menu", callback_data="m:semua")],
    [Btn("🏠 Beranda", callback_data="m:beranda")],
])


def halaman(kunci):
    if kunci in KATEGORI:
        judul, daftar = KATEGORI[kunci]
        return kartu(judul, *map(blok, daftar))
    if kunci == "semua":
        bagian = [f"<b>【 {judul} 】</b>\n\n" + "\n\n".join(map(blok, daftar))
                  for judul, daftar in KATEGORI.values()]
        return kartu("📋 DAFTAR SELURUH PERINTAH", *bagian)
    return kartu("🤖 PUSAT KENDALI GRUP", "Selamat datang di layanan moderasi grup.",
                 "Silakan pilih kategori di bawah ini, atau tekan <b>Semua Menu</b> "
                 "untuk melihat seluruh perintah.")


@owner
async def menu(update, ctx):
    await update.effective_chat.send_message(halaman("beranda"), reply_markup=TOMBOL)


async def klik_menu(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS\n\nMohon maaf, tombol ini hanya dapat digunakan oleh pengelola bot.", show_alert=True)
    await q.answer()
    try:
        await q.edit_message_text(halaman(q.data[2:]), reply_markup=TOMBOL)
    except TelegramError:
        pass  # halaman sama ditekan dua kali
