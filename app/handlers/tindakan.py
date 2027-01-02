"""Ban, kick, bisukan."""
import re
from datetime import datetime, timedelta

from telegram import ChatPermissions

from app.config import OWNERS, TZ
from app.handlers.pengguna import cari_target
from app.utils import bantuan, balas, daftar_admin, nama, owner, tandai_gagal

HASIL = {
    "ban": ("⛔ ANGGOTA DIBLOKIR", "Anggota telah dikeluarkan secara permanen dari grup."),
    "unban": ("✅ BLOKIR DICABUT", "Anggota sudah dapat bergabung kembali ke grup."),
    "kick": ("🚪 ANGGOTA DIKELUARKAN", "Anggota telah dikeluarkan dari grup."),
    "mute": ("🔇 AKSES DIBATASI", "Hak mengirim pesan telah dibatasi."),
    "unmute": ("🔊 AKSES DIPULIHKAN", "Hak mengirim pesan telah dipulihkan."),
}


async def bisukan(chat, user_id, menit=None):
    until = datetime.now(TZ) + timedelta(minutes=menit) if menit else None
    await chat.restrict_member(user_id, ChatPermissions.no_permissions(), until_date=until)


@owner(hanya_grup=True)
async def tindak(update, ctx):
    msg, chat = update.effective_message, update.effective_chat
    cmd = msg.text.split()[0][1:].split("@")[0].lower()
    uid, user, args, gagal = await cari_target(update, ctx)
    if gagal:
        tandai_gagal(update.effective_message)
        return await balas(update, "ℹ️ INFORMASI", gagal)
    if not uid:
        return await bantuan(update, cmd)
    label = nama(user) if user else f"<code>{uid}</code>"
    if cmd in ("ban", "kick", "mute") and (uid in OWNERS or uid in await daftar_admin(chat)):
        tandai_gagal(update.effective_message)
        return await balas(update, "⛔ TINDAKAN DITOLAK", "Pemilik dan admin grup tidak dapat dikenai tindakan.")

    info = ""
    if cmd == "ban":
        await chat.ban_member(uid)
    elif cmd == "unban":
        await chat.unban_member(uid, only_if_banned=True)
    elif cmd == "kick":
        await chat.ban_member(uid)
        await chat.unban_member(uid)
    elif cmd == "mute":
        menit = None
        if args:
            m = re.fullmatch(r"([1-9]\d{0,3})([mjh])", args[0].lower())
            if not m:
                return await bantuan(update, "mute")
            menit = int(m[1]) * {"m": 1, "j": 60, "h": 1440}[m[2]]
        await bisukan(chat, uid, menit)
        satuan = {"m": "menit", "j": "jam", "h": "hari"}
        info = f"Durasi: {m[1] + ' ' + satuan[m[2]] if args else 'tanpa batas waktu'}"
    elif cmd == "unmute":
        await chat.restrict_member(uid, ChatPermissions.all_permissions())
    judul, kalimat = HASIL[cmd]
    await balas(update, judul, f"Anggota: {label}", kalimat, *([info] if info else []))
