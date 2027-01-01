"""Anti link, anti promosi, anti spam."""
import re
import time
import unicodedata
from collections import defaultdict, deque
from datetime import datetime, timedelta

from telegram import ChatPermissions
from telegram.error import TelegramError

from app import riwayat
from app.config import (DUP_MAX, DUP_SEC, FLOOD_MAX, FLOOD_MUTE_MIN, FLOOD_SEC, MAX_WARN,
                        OWNERS, TZ, WARN_MUTE_MIN, log)
from app.database import grup, save
from app.samaran import cari_kata, link_samar, nomor_samar, varian
from app.handlers.kalkulator import jawab_hitung
from app.utils import esc, kartu, daftar_admin, nama

LEET = str.maketrans("013457@$", "oieastas")
RE_LINK = re.compile(
    r"(https?://|www\.|tg://|\bt\s*\.\s*me\b|\btelegram\s*\.\s*(me|dog)\b|\bwa\s*\.\s*me\b|"
    r"\b[a-z0-9-]{2,}(\.|\s*[\[\(]\s*(dot|\.)\s*[\]\)]\s*)"
    r"(com|net|org|id|io|me|xyz|co|info|biz|link|site|online|shop|store|top|vip|club|app|ly|gg)\b)")
# huruf Kiril/Yunani yang mirip Latin, sering dipakai untuk mengelabui filter
MIRIP = str.maketrans("аеорсухіјѕԁοαερ", "aeopcyxijsdoaep")
RE_AJAKAN = re.compile(
    r"\b(?:cek|lihat|liat|klik)\s+(?:di\s+)?(?:bio|profile?)\b"
    r"|\b(?:minat|berminat|order|info\s+lebih(?:\s+lanjut)?)\b.{0,25}\b(?:pm|dm|japri|inbox)\b"
    r"|\bopen\s*(?:bo|order|jasa|reseller|member|po)\b"
    r"|\b(?:join|gabung|masuk)\s+(?:ke\s+)?(?:grup|group|gc|gb|channel|ch)\b")
RE_NOMOR = re.compile(r"(\+62|\b62|\b08)[\s.-]?\d(?:[\s.-]?\d){7,11}\b")


def bersihkan(teks):
    t = unicodedata.normalize("NFKC", teks).lower()
    t = "".join(c for c in t if unicodedata.category(c) not in ("Cf", "Mn"))  # karakter tak terlihat
    t = t.translate(MIRIP)
    # gabungkan huruf yang dipisah: "p r o m o" -> "promo"
    return re.sub(r"\b(?:\w[\s._*-]){2,}\w\b", lambda m: re.sub(r"[\s._*-]", "", m[0]), t)


def pelanggaran(msg, g):
    teks = bersihkan(msg.text or msg.caption or "")
    tipe = {e.type for e in (*msg.entities, *msg.caption_entities)}
    if g["antilink"] and (tipe & {"url", "text_link"} or RE_LINK.search(teks)
                          or link_samar(msg.text or msg.caption or "")):
        return "Pengiriman tautan"
    if not g["antipromo"]:
        return None
    if msg.forward_origin:
        return "Pengiriman pesan terusan"
    if msg.via_bot or msg.reply_markup:
        return "Promosi melalui bot atau tombol"
    if msg.contact or msg.story:
        return "Pembagian kontak atau story"
    if "mention" in tipe:
        return "Penyebutan username"
    asli = msg.text or msg.caption or ""
    if RE_NOMOR.search(teks) or nomor_samar(asli):
        return "Pembagian nomor telepon"
    if any(RE_AJAKAN.search(v) for v in varian(asli)):
        return "Ajakan promosi"
    if cari_kata(asli, g["kata"]):
        return "Penggunaan kata promosi"
    pengirim = getattr(msg, "from_user", None)
    if pengirim and not getattr(msg, "sender_chat", None):  # promosi dititipkan di nama akun
        nama_akun = bersihkan(pengirim.full_name)
        if RE_LINK.search(nama_akun) or RE_AJAKAN.search(nama_akun) or link_samar(nama_akun):
            return "Nama akun berisi promosi"
    return None


async def bisukan(chat, user_id, menit=None):
    until = datetime.now(TZ) + timedelta(minutes=menit) if menit else None
    await chat.restrict_member(user_id, ChatPermissions.no_permissions(), until_date=until)


jejak = defaultdict(lambda: deque(maxlen=20))


def cek_spam(msg):
    q = jejak[(msg.chat_id, msg.from_user.id)]
    now = time.time()
    isi = msg.text or msg.caption or getattr(msg.sticker, "file_unique_id", None)
    q.append((now, msg.message_id, isi, msg.media_group_id))
    # album dihitung sebagai satu pesan
    banjir = {m[3] or m[1]: m[1] for m in q if now - m[0] <= FLOOD_SEC}
    sama = [m for m in q if isi and m[2] == isi and now - m[0] <= DUP_SEC]
    if len(banjir) > FLOOD_MAX or len(sama) >= DUP_MAX:
        ids = [m[1] for m in q if now - m[0] <= DUP_SEC]
        q.clear()
        return ids
    return None


async def hapus_pesan(ctx):
    chat_id, ids = ctx.job.data
    try:
        await ctx.bot.delete_messages(chat_id, ids)
        riwayat.buang(chat_id, ids)
    except TelegramError as e:
        log.warning("Gagal menghapus di %s: %s", chat_id, e.message)


def kutipan(msg, g):
    """Kutipan pesan pelanggar. Link, nomor, username, dan kata promosi disensor,
    sehingga tetap aman dibaca setelah pesan aslinya dihapus."""
    teks = bersihkan(msg.text or msg.caption or "") or "(media)"
    teks = re.sub(r"\S*(?:://|www\.|t\.me|wa\.me|\w\.[a-z]{2,})\S*|@\w+|\+?\d[\d\s.-]{7,}\d", "***", teks)
    for k in g["kata"]:
        teks = re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", "***", teks)
    pengirim = msg.sender_chat.title if msg.sender_chat else msg.from_user.full_name
    return f"<blockquote><b>{esc(pengirim)}</b>\n{esc(teks[:80])}</blockquote>"


async def tegur(ctx, msg, ids, judul, *baris):
    """Hapus pelanggaran saat itu juga, lalu kirim peringatan."""
    try:
        await ctx.bot.delete_messages(msg.chat_id, ids)
        riwayat.buang(msg.chat_id, ids)
    except TelegramError as e:  # peringatan tetap dikirim
        log.warning("Gagal menghapus di %s: %s", msg.chat_id, e.message)
    # dikirim sebagai pesan baru, karena pesan pelanggar sudah tidak ada untuk dibalas
    await ctx.bot.send_message(
        msg.chat_id, kutipan(msg, grup(msg.chat_id)) + "\n" + kartu(judul, *baris),
        message_thread_id=msg.message_thread_id if msg.is_topic_message else None)


async def moderasi(update, ctx):
    msg, chat, user = update.effective_message, update.effective_chat, update.effective_user
    if msg.is_automatic_forward or (msg.sender_chat and msg.sender_chat.id == chat.id):
        return  # channel tertaut & admin anonim
    g = grup(chat.id)
    try:
        if not msg.sender_chat:
            if user.id in OWNERS or user.id in await daftar_admin(chat):
                if user.id in OWNERS and (msg.text or "").strip().endswith("="):
                    await jawab_hitung(update, msg.text.strip()[:-1])
                return
            if g["antispam"] and not update.edited_message:
                ids = cek_spam(msg)
                if ids:
                    await bisukan(chat, user.id, FLOOD_MUTE_MIN)
                    return await tegur(ctx, msg, ids, "🚨 AKTIVITAS SPAM TERDETEKSI", f"Pengguna: {nama(user)}",
                                       f"Akses mengirim pesan dibatasi selama {FLOOD_MUTE_MIN} menit.")
        alasan = pelanggaran(msg, g)
        if not alasan:
            return
        if msg.sender_chat:  # dikirim sebagai channel: tanpa peringatan akun
            return await tegur(ctx, msg, [msg.message_id], "⚠️ PELANGGARAN PERATURAN", f"Keterangan: {alasan}")
        uid = str(user.id)
        jumlah = g["warn"].get(uid, 0) + 1
        hukuman = f"Peringatan: <b>{jumlah}/{MAX_WARN}</b>"
        if jumlah >= MAX_WARN:
            await bisukan(chat, user.id, WARN_MUTE_MIN)
            jumlah, hukuman = 0, f"Akses mengirim pesan dibatasi selama {WARN_MUTE_MIN} menit."
        g["warn"][uid] = jumlah
        save()
        await tegur(ctx, msg, [msg.message_id], "⚠️ PELANGGARAN PERATURAN", f"Pengguna: {nama(user)}",
                    f"Keterangan: {alasan}", hukuman)
    except TelegramError as e:
        log.warning("Moderasi gagal di %s: %s", chat.id, e.message)
