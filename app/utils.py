"""Fungsi bantu dan pembatasan akses."""
import html
import time
from datetime import datetime

from telegram import Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

from app import jarak
from app.antiganda import baru_saja, catat
from app.config import OWNERS, TZ, log
from app.panduan import IKON, PANDUAN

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


def owner(func=None, *, hanya_grup=False, ikut_grup=False):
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
            # perintah ketik yang sama persis dan beruntun hanya dijalankan sekali
            kunci = None
            if not hasattr(msg, "dari_isian"):  # bukan dari tombol atau isian
                balasan = msg.reply_to_message
                kunci = ("perintah", user.id, chat.id, msg.text,
                         balasan.message_id if balasan else None)
                if baru_saja(kunci):
                    return
            tujuan = update
            try:
                if (hanya_grup or ikut_grup) and chat.type == "private":
                    cmd = msg.text.split()[0][1:].split("@")[0].lower()
                    cid = jarak.aktif(user.id)
                    if hanya_grup and cmd in jarak.HANYA_DI_GRUP:
                        return await balas(update, "ℹ️ INFORMASI", "Perintah ini dijalankan langsung di dalam grup.")
                    if hanya_grup and not cid:
                        return await balas(update, "ℹ️ GRUP BELUM TERHUBUNG", "Pastikan bot sudah menjadi admin grup.")
                    if cid:
                        tujuan = await jarak.alihkan(update, ctx, cmd, cid)
                await f(tujuan, ctx)
                if tujuan is not update and cmd in ("hapus", "hapususer", "buka", "tutup", "pengumuman"):
                    await balas(update, "📨 DITERUSKAN KE GRUP", f"<b>{esc(tujuan.effective_chat.title)}</b>")
            except TelegramError as e:
                tandai_gagal(msg)
                await balas(update, "❌ GAGAL", esc(e.message),
                            "Mohon pastikan bot telah menjadi admin dengan izin lengkap.")
            except Exception as e:  # jangan diam: laporkan ke owner
                log.error("Perintah gagal", exc_info=e)
                tandai_gagal(msg)
                await balas(update, "❌ GAGAL", esc(f"{type(e).__name__}: {e}"))
            finally:
                if kunci:
                    catat(kunci)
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
    return f"{IKON.get(cmd, '▪️')} <b>/{cmd}</b>\n{esc(ket)}\n{baris}"


async def bantuan(update, cmd):
    msg = update.effective_message
    if getattr(msg, "dari_isian", False):  # jangan suruh mengetik perintah; tanyakan ulang
        return tandai_gagal(msg, salah=True)
    await balas(update, "ℹ️ PANDUAN PENGGUNAAN", blok(cmd))
