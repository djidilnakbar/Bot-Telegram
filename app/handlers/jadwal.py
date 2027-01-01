"""Buka/tutup grup manual dan otomatis."""
import re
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
    try:
        await bot.set_chat_permissions(chat_id, baru, use_independent_chat_permissions=True)
    except TelegramError as e:
        if "modified" not in e.message.lower():  # izin sudah sama: bukan kegagalan
            raise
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
        # terima "07:00 - 23:00", "07:00-23:00", atau "07:00 23:00"
        cocok = re.fullmatch(r"(\d{1,2}:\d{2})(?:\s*[-–—]\s*|\s+)(\d{1,2}:\d{2})", " ".join(ctx.args))
        if not cocok:
            raise ValueError
        a, b = [datetime.strptime(x, "%H:%M").strftime("%H:%M") for x in cocok.groups()]
        if a == b:
            raise ValueError
    except ValueError:
        return await bantuan(update, "jadwal")
    saya = await update.effective_chat.get_member(ctx.bot.id)
    if not getattr(saya, "can_restrict_members", False):
        return await balas(update, "❌ IZIN KURANG",
                           "Jadikan bot admin dengan izin <b>Blokir/Batasi pengguna</b>, lalu ulangi.")
    g["jadwal"], g["jadwal_state"] = [a, b], None
    save()
    await balas(update, "⏰ JADWAL AKTIF", f"<b>{a} - {b} WIB</b>", f"Buka: {a} WIB\nTutup: {b} WIB",
                f"Jam sekarang: {datetime.now(TZ):%H:%M} WIB",
                "Admin grup tetap bisa mengirim pesan saat grup ditutup.")
    await terapkan(ctx.bot, update.effective_chat.id)


def harus_buka(a, b):
    now = datetime.now(TZ).strftime("%H:%M")
    return a <= now < b if a < b else (now >= a or now < b)  # bisa lewat tengah malam


sudah_lapor = set()


async def terapkan(bot, chat_id):
    """Samakan status grup dengan jadwal. Kegagalan dilaporkan sekali ke grup."""
    g = grup(chat_id)
    if not g.get("jadwal"):
        return
    buka = harus_buka(*g["jadwal"])
    if buka == g["jadwal_state"]:
        return
    try:
        await atur_grup(bot, chat_id, buka)
        g["jadwal_state"] = buka
        save()
        sudah_lapor.discard(chat_id)
    except TelegramError as e:
        log.warning("Jadwal gagal di %s: %s", chat_id, e.message)
        if chat_id not in sudah_lapor:
            sudah_lapor.add(chat_id)
            await bot.send_message(chat_id, kartu("❌ JADWAL GAGAL", e.message))


async def cek_jadwal(ctx):
    for cid in list(data):
        try:
            await terapkan(ctx.bot, int(cid))
        except TelegramError as e:  # satu grup gagal tidak menghentikan grup lain
            log.warning("Jadwal %s: %s", cid, e.message)
