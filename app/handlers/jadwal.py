"""Buka/tutup grup manual dan otomatis."""
from datetime import datetime

from telegram import ChatPermissions
from telegram.error import TelegramError

from app.config import TZ, log
from app.database import data, grup, save
from app.utils import bantuan, balas, kartu, owner

async def atur_grup(bot, chat_id, buka):
    g = grup(chat_id)
    izin = (await bot.get_chat(chat_id)).permissions
    if buka:
        simpan = g["izin"]
        baru = ChatPermissions(**simpan) if simpan else ChatPermissions(
            can_send_messages=True, can_send_audios=True, can_send_documents=True,
            can_send_photos=True, can_send_videos=True, can_send_video_notes=True,
            can_send_voice_notes=True, can_send_polls=True,
            can_send_other_messages=True, can_add_web_page_previews=True,
            can_invite_users=True)
    else:
        if izin and izin.can_send_messages:  # simpan izin asli sebelum ditutup
            g["izin"] = izin.to_dict()
        baru = ChatPermissions.no_permissions()
    await bot.set_chat_permissions(chat_id, baru, use_independent_chat_permissions=True)
    save()
    await bot.send_message(chat_id, kartu(
        "🔓 GRUP DIBUKA" if buka else "🔒 GRUP DITUTUP",
        "Silakan mengobrol dengan tertib." if buka else "Sampai jumpa saat grup dibuka kembali."))


@owner(hanya_grup=True)
async def buka_tutup(update, ctx):
    buka = update.effective_message.text.lower().startswith("/buka")
    await atur_grup(ctx.bot, update.effective_chat.id, buka)


@owner(hanya_grup=True)
async def jadwal(update, ctx):
    g = grup(update.effective_chat.id)
    if ctx.args == ["off"]:
        g["jadwal"] = g["jadwal_state"] = None
        save()
        return await balas(update, "✅ JADWAL DIMATIKAN", "Status grup tidak berubah.")
    try:
        a, b = [datetime.strptime(x, "%H:%M").strftime("%H:%M") for x in ctx.args]
        if a == b:
            raise ValueError
    except ValueError:
        return await bantuan(update, "jadwal")
    g["jadwal"], g["jadwal_state"] = [a, b], None
    save()
    await balas(update, "⏰ JADWAL AKTIF", f"Buka: <b>{a} WIB</b>", f"Tutup: <b>{b} WIB</b>")


async def cek_jadwal(ctx):
    now = datetime.now(TZ).strftime("%H:%M")
    for cid, g in list(data.items()):
        if not g.get("jadwal"):
            continue
        a, b = g["jadwal"]
        buka = a <= now < b if a < b else (now >= a or now < b)  # bisa lewat tengah malam
        if buka != g["jadwal_state"]:
            try:
                await atur_grup(ctx.bot, int(cid), buka)
                g["jadwal_state"] = buka
                save()
            except TelegramError as e:
                log.warning("Jadwal gagal di %s: %s", cid, e.message)
