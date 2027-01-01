"""Beranda dan daftar semua menu."""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS
from app.panduan import KATEGORI
from app.utils import blok, kartu, owner

KE_MENU = InlineKeyboardMarkup([[Btn("📋 Menu", callback_data="m:semua")]])
KE_BERANDA = InlineKeyboardMarkup([[Btn("🏠 Beranda", callback_data="m:beranda")]])


def beranda():
    return (kartu("🤖 BERANDA", "Selamat datang di bot moderasi grup.",
                  "Tekan tombol <b>Menu</b> untuk melihat semua perintah."), KE_MENU)


def semua_menu():
    bagian = [f"<b>【 {judul} 】</b>\n\n" + "\n\n".join(map(blok, daftar))
              for judul, daftar in KATEGORI.values()]
    return kartu("📋 SEMUA MENU", *bagian), KE_BERANDA


@owner
async def menu(update, ctx):
    perintah = update.effective_message.text.lower()
    teks, tombol = semua_menu() if perintah.startswith("/menu") else beranda()
    await update.effective_chat.send_message(teks, reply_markup=tombol)


async def klik_menu(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("Akses ditolak.", show_alert=True)
    await q.answer()
    teks, tombol = semua_menu() if q.data == "m:semua" else beranda()
    try:
        await q.edit_message_text(teks, reply_markup=tombol)
    except TelegramError:
        pass  # tombol ditekan dua kali
