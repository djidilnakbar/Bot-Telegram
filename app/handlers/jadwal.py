"""Buka/tutup grup manual dan otomatis."""
import re
from datetime import datetime

from telegram import ChatPermissions, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest, TelegramError

from app import jarak
from app.config import OWNERS, TZ, log
from app.database import data, grup, save
from app.utils import zona, bantuan, balas, esc, kartu, owner, tandai_gagal

# izin anggota saat grup dibuka, bila belum ada izin asli yang tersimpan
IZIN_BUKA = {k: True for k in (
    "can_send_messages", "can_send_audios", "can_send_documents", "can_send_photos",
    "can_send_videos", "can_send_video_notes", "can_send_voice_notes", "can_send_polls",
    "can_send_other_messages", "can_add_web_page_previews", "can_invite_users")}
TOMBOL_BUKA = InlineKeyboardMarkup(
    [[InlineKeyboardButton("🔓 Buka Grup (Owner)", callback_data="j:buka")]])


async def atur_grup(bot, chat_id, buka):
    g = grup(chat_id)
    izin = (await bot.get_chat(chat_id)).permissions
    if buka:
        simpan = g.get("izin")
        if not (simpan and simpan.get("can_send_messages")):
            simpan = IZIN_BUKA
        # de_json: aman walau Telegram mengirim jenis izin yang belum dikenal library
        baru = ChatPermissions.de_json(dict(simpan), bot)
    else:
        if izin and izin.can_send_messages:  # simpan izin asli sebelum ditutup
            g["izin"] = izin.to_dict()
            save()
        baru = ChatPermissions.no_permissions()
    try:
        await bot.set_chat_permissions(chat_id, baru, use_independent_chat_permissions=True)
    except BadRequest as e:
        if "not_modified" not in e.message.lower().replace(" ", "_"):  # izin sudah sama
            raise
    if buka:  # pastikan grup benar-benar terbuka sebelum diumumkan
        hasil = (await bot.get_chat(chat_id)).permissions
        if not (hasil and hasil.can_send_messages):
            raise TelegramError("Izin kirim pesan masih tertutup. Periksa izin admin bot.")
    save()
    jam = g.get("jadwal")
    if buka:
        judul = "🔓 GRUP TELAH DIBUKA"
        baris = ["Selamat beraktivitas. Diskusi grup sudah dapat dilanjutkan.",
                 "Mohon menjaga kesopanan dan mematuhi peraturan grup."]
        if jam:
            baris.append(f"🕒 Jam operasional: <b>{jam[0]} - {jam[1]} {zona()}</b>")
    else:
        judul = "🔒 GRUP TELAH DITUTUP"
        baris = ["Sesi diskusi untuk saat ini telah berakhir.",
                 "Terima kasih atas partisipasi Anda."]
        if jam:
            baris.append(f"🕒 Grup dibuka kembali pukul <b>{jam[0]} {zona()}</b>.")
    await bot.send_message(chat_id, kartu(judul, *baris),
                           reply_markup=None if buka else TOMBOL_BUKA)


@owner(hanya_grup=True)
async def buka_tutup(update, ctx):
    buka = update.effective_message.text.lower().startswith("/buka")
    await atur_grup(ctx.bot, update.effective_chat.id, buka)


async def klik_buka(update, ctx):
    """Tombol pada pesan penutupan: owner tetap bisa membuka walau tidak bisa mengetik."""
    q, chat = update.callback_query, update.effective_chat
    if q.from_user.id not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS\n\nMohon maaf, tombol ini hanya dapat digunakan oleh pengelola bot.", show_alert=True)
    await q.answer("Permintaan diterima. Grup sedang dibuka.")
    try:
        await atur_grup(ctx.bot, chat.id, True)
        await q.edit_message_reply_markup(None)
    except Exception as e:
        log.error("Gagal membuka %s", chat.id, exc_info=e)
        await chat.send_message(kartu("❌ GAGAL MEMBUKA GRUP", esc(e),
                                      "Mohon pastikan bot berstatus admin dengan izin <b>Blokir/Batasi pengguna</b>."))


@owner(hanya_grup=True)
async def jadwal(update, ctx):
    g = grup(update.effective_chat.id)
    if ctx.args == ["off"]:
        g["jadwal"] = g["jadwal_state"] = None
        save()
        return await balas(update, "⏰ JADWAL DINONAKTIFKAN", "Pembukaan dan penutupan grup secara otomatis telah dihentikan.")
    try:
        # terima "07:00 - 23:00", "07:00-23:00", atau "07:00 23:00"
        cocok = re.fullmatch(r"(\d{1,2}:\d{2})(?:\s*[-–—]\s*|\s+)(\d{1,2}:\d{2})", 
                             re.sub(rf"\s*\b{zona()}\b", "", " ".join(ctx.args), flags=re.I).strip().replace(".", ":"))
        if not cocok:
            raise ValueError
        a, b = [datetime.strptime(x, "%H:%M").strftime("%H:%M") for x in cocok.groups()]
        if a == b:
            raise ValueError
    except ValueError:
        return await bantuan(update, "jadwal")
    saya = await update.effective_chat.get_member(ctx.bot.id)
    if not getattr(saya, "can_restrict_members", False):
        tandai_gagal(update.effective_message)
        return await balas(update, "❌ IZIN BELUM LENGKAP",
                           "Mohon jadikan bot sebagai admin dengan izin <b>Blokir/Batasi pengguna</b>, lalu ulangi perintah.")
    g["jadwal"], g["jadwal_state"] = [a, b], None
    save()
    await balas(update, "⏰ JADWAL OPERASIONAL GRUP",
                "Jadwal buka dan tutup grup telah ditetapkan.",
                f"🟢 Dibuka: <b>{a} {zona()}</b>\n🔴 Ditutup: <b>{b} {zona()}</b>",
                "Berlaku otomatis setiap hari. Terima kasih atas perhatiannya.")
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
    except Exception as e:
        log.warning("Jadwal gagal di %s: %s", chat_id, e)
        if chat_id not in sudah_lapor:
            sudah_lapor.add(chat_id)
            await bot.send_message(chat_id, kartu("❌ JADWAL GAGAL", esc(e)))


async def cek_jadwal(ctx):
    for cid in list(data):
        if cid not in jarak.simpanan["grup"]:
            continue
        try:
            await terapkan(ctx.bot, int(cid))
        except Exception as e:  # satu grup gagal tidak menghentikan grup lain
            log.warning("Jadwal %s: %s", cid, e.message)
