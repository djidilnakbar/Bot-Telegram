"""Anti link, anti promosi, anti spam."""
import re
import time
import unicodedata
from collections import defaultdict, deque
from datetime import datetime, timedelta

from telegram import ChatPermissions
from telegram.error import TelegramError

from app.config import (DUP_MAX, DUP_SEC, FLOOD_MAX, FLOOD_MUTE_MIN, FLOOD_SEC, MAX_WARN,
                        OWNERS, TZ, WARN_MUTE_MIN, log)
from app.database import grup, save
from app.handlers.kalkulator import jawab_hitung
from app.utils import balas, daftar_admin, nama

LEET = str.maketrans("013457@$", "oieastas")
RE_LINK = re.compile(
    r"(https?://|www\.|tg://|\bt\s*\.\s*me\b|\btelegram\s*\.\s*(me|dog)\b|\bwa\s*\.\s*me\b|"
    r"\b[a-z0-9-]{2,}(\.|\s*[\[\(]\s*(dot|\.)\s*[\]\)]\s*)"
    r"(com|net|org|id|io|me|xyz|co|info|biz|link|site|online|shop|store|top|vip|club|app|ly|gg)\b)")
RE_NOMOR = re.compile(r"(\+62|\b62|\b08)[\s.-]?\d(?:[\s.-]?\d){7,11}\b")


def bersihkan(teks):
    t = unicodedata.normalize("NFKC", teks).lower()
    t = "".join(c for c in t if unicodedata.category(c) != "Cf")  # karakter tak terlihat
    # gabungkan huruf yang dipisah: "p r o m o" -> "promo"
    return re.sub(r"\b(?:\w[\s._*-]){2,}\w\b", lambda m: re.sub(r"[\s._*-]", "", m[0]), t)


def pelanggaran(msg, g):
    teks = bersihkan(msg.text or msg.caption or "")
    tipe = {e.type for e in (*msg.entities, *msg.caption_entities)}
    if g["antilink"] and (tipe & {"url", "text_link"} or RE_LINK.search(teks)):
        return "Mengirim link"
    if not g["antipromo"]:
        return None
    if msg.forward_origin:
        return "Pesan terusan"
    if msg.via_bot or msg.reply_markup:
        return "Promosi lewat bot/tombol"
    if msg.contact or msg.story:
        return "Membagikan kontak/story"
    if "mention" in tipe:
        return "Mention username"
    if RE_NOMOR.search(teks):
        return "Membagikan nomor telepon"
    for varian in (teks, teks.translate(LEET)):
        for k in g["kata"]:
            if re.search(rf"(?<!\w){re.escape(k)}(?!\w)", varian):
                return "Kata promosi"
    return None


async def bisukan(chat, user_id, menit=None):
    until = datetime.now(TZ) + timedelta(minutes=menit) if menit else None
    await chat.restrict_member(user_id, ChatPermissions.no_permissions(), until_date=until)


riwayat = defaultdict(lambda: deque(maxlen=20))


def cek_spam(msg):
    q = riwayat[(msg.chat_id, msg.from_user.id)]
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
                    await chat.delete_messages(ids)
                    return await balas(update, "🚨 ANTI SPAM",
                                       f"{nama(user)} dibisukan {FLOOD_MUTE_MIN} menit.")
        alasan = pelanggaran(msg, g)
        if not alasan:
            return
        await msg.delete()
        if msg.sender_chat:  # kirim sebagai channel: cukup hapus
            return
        uid = str(user.id)
        jumlah = g["warn"].get(uid, 0) + 1
        hukuman = f"Peringatan: <b>{jumlah}/{MAX_WARN}</b>"
        if jumlah >= MAX_WARN:
            await bisukan(chat, user.id, WARN_MUTE_MIN)
            jumlah, hukuman = 0, f"Dibisukan {WARN_MUTE_MIN} menit."
        g["warn"][uid] = jumlah
        save()
        await balas(update, "⚠️ PELANGGARAN", f"Pengguna: {nama(user)}",
                    f"Alasan: {alasan}", hukuman)
    except TelegramError as e:
        log.warning("Moderasi gagal di %s: %s", chat.id, e.message)
