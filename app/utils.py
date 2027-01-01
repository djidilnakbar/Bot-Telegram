"""Fungsi bantu dan pembatasan akses."""
import html
import time
from datetime import datetime

from telegram import Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

from app.config import OWNERS, TZ, log
from app.panduan import PANDUAN

def esc(x):
    return html.escape(str(x))


def nama(user):
    return f'<a href="tg://user?id={user.id}">{esc(user.full_name)}</a>'


def zona():
    """WIB, WITA, atau WIT sesuai TIMEZONE di .env."""
    return datetime.now(TZ).tzname()


def kartu(judul, *baris):
    return f"<b>{judul}</b>\n━━━━━━━━━━━━━━━\n\n" + "\n\n".join(baris)


def tandai_gagal(msg, salah=False):
    """Beri tahu pemroses isian bahwa perintah belum berhasil."""
    if getattr(msg, "dari_isian", False):
        msg.gagal, msg.salah = True, salah


async def balas(update, judul, *baris):
    msg = update.effective_message
    target = msg.reply_to_message
    if not target or target.forum_topic_created:
        target = msg
    try:
        await target.reply_text(kartu(judul, *baris))
    except TelegramError:  # pesan target sudah terhapus
        await update.effective_chat.send_message(kartu(judul, *baris))


def isi_perintah(msg):
    """Teks setelah perintah, baris baru tetap dipertahankan."""
    bagian = (msg.text or "").split(maxsplit=1)
    return bagian[1] if len(bagian) > 1 else ""


def owner(func=None, *, hanya_grup=False):
    def bungkus(f):
        async def jalan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
            user, chat = update.effective_user, update.effective_chat
            msg = update.effective_message
            if msg.sender_chat and msg.sender_chat.id == chat.id:  # admin anonim
                return await balas(update, "ℹ️ ADMIN ANONIM",
                                   "Bot tidak dapat mengenali pengirim anonim.",
                                   "Matikan <b>Tetap Anonim</b> pada hak admin Anda, lalu ulangi perintah.")
            if not user or user.id not in OWNERS:
                return
            if hanya_grup and chat.type == "private":
                return await balas(update, "ℹ️ INFORMASI", "Perintah ini hanya dapat digunakan di dalam grup.")
            try:
                await f(update, ctx)
            except TelegramError as e:
                tandai_gagal(msg)
                await balas(update, "❌ GAGAL", esc(e.message),
                            "Mohon pastikan bot telah menjadi admin dengan izin lengkap.")
            except Exception as e:  # jangan diam: laporkan ke owner
                log.error("Perintah gagal", exc_info=e)
                tandai_gagal(msg)
                await balas(update, "❌ GAGAL", esc(f"{type(e).__name__}: {e}"))
        return jalan
    return bungkus(func) if func else bungkus


cache_admin = {}


async def daftar_admin(chat):
    waktu, ids = cache_admin.get(chat.id, (0, set()))
    if time.time() - waktu > 60:
        ids = {a.user.id for a in await chat.get_administrators()}
        cache_admin[chat.id] = (time.time(), ids)
    return ids


def blok(cmd):
    """Satu blok panduan. Contoh di dalam <code> bisa disalin dengan sekali ketuk."""
    ket, contoh = PANDUAN[cmd]
    baris = "\n".join(f"<code>{esc(c)}</code>" for c in contoh)
    return f"▪️ <b>/{cmd}</b>\n{esc(ket)}\n{baris}"


async def bantuan(update, cmd):
    msg = update.effective_message
    if getattr(msg, "dari_isian", False):  # jangan suruh mengetik perintah; tanyakan ulang
        return tandai_gagal(msg, salah=True)
    await balas(update, "ℹ️ PANDUAN PENGGUNAAN", blok(cmd))
