"""Pengelolaan channel, dikendalikan owner lewat chat pribadi dengan bot.

Posting di channel tidak memuat identitas penulisnya, sehingga perintah
tidak diterima dari dalam channel agar akses tetap khusus owner.
"""
import json
import time

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app import jarak
from app.config import OWNERS, ROOT, log
from app.handlers.hapus import MAKS_ANGKA, MAKS_RENTANG, hapus_banyak
from app.utils import balas, bantuan, esc, isi_perintah, kartu, owner, tandai_gagal

BERKAS = ROOT / "channel.json"
BATAS_KONFIRMASI = 60

data = json.loads(BERKAS.read_text("utf-8")) if BERKAS.exists() else {}
data.setdefault("channel", {})  # id -> judul


def simpan_data():
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(BERKAS)


def atur(cid, nama):
    """Simpan channel target; channel lain dari versi lama ikut dibersihkan."""
    if data["channel"] != {str(cid): nama}:
        data["channel"] = {str(cid): nama}
        simpan_data()


def aktif(uid=None):
    return next((int(c) for c in data["channel"]), None)


def judul(cid):
    return esc(data["channel"].get(str(cid), cid))


def pribadi(f):
    """Khusus owner, khusus chat pribadi."""
    async def jalan(update, ctx):
        if update.effective_chat.type != "private":
            return await balas(update, "ℹ️ INFORMASI",
                               "Perintah channel hanya digunakan di chat pribadi dengan bot.")
        await f(update, ctx)
    return owner(jalan)


async def _channel_aktif(update):
    cid = aktif()
    if not cid:
        tandai_gagal(update.effective_message)
        await balas(update, "ℹ️ CHANNEL BELUM TERHUBUNG",
                    "Pastikan bot sudah menjadi admin channel, lalu mulai ulang bot.")
    return cid


@pribadi
async def post(update, ctx):
    """/post dan /postpin: kirim teks, atau salin pesan yang dibalas (termasuk media)."""
    msg = update.effective_message
    sematkan = msg.text.split()[0].split("@")[0].lower() == "/postpin"
    teks, r = isi_perintah(msg).strip(), msg.reply_to_message
    if not r and not teks:
        return await bantuan(update, "postpin" if sematkan else "post")
    cid = await _channel_aktif(update)
    if not cid:
        return
    from app.handlers.channel_pro import kirim, muatan  # hindari impor melingkar
    nomor = await kirim(ctx.bot, cid, muatan(msg, teks))
    hasil = f"Posting berhasil dikirim ke <b>{judul(cid)}</b>.\nNomor posting: <code>{nomor}</code>"
    if sematkan:
        try:
            await ctx.bot.pin_chat_message(cid, nomor)
            hasil += "\nPosting telah disematkan."
        except TelegramError as e:  # posting sudah terkirim, jangan dianggap gagal
            hasil += f"\nSematan gagal: {esc(e.message)}"
    await balas(update, "✅ POSTING TERKIRIM", hasil)


@pribadi
async def unpinchannel(update, ctx):
    cid = await _channel_aktif(update)
    if not cid:
        return
    await ctx.bot.unpin_all_chat_messages(cid)
    await balas(update, "📍 SEMATAN DILEPAS", f"Seluruh sematan di <b>{judul(cid)}</b> telah dilepas.")


async def bersihkan_channel(bot, cid, jumlah):
    """Hapus posting terbaru. Nomor posting terakhir dicari lewat pesan senyap."""
    penanda = await bot.send_message(cid, "⏳", disable_notification=True)
    akhir = penanda.message_id
    try:
        _, gagal = await hapus_banyak(bot, cid, range(max(2, akhir - jumlah), akhir))
    finally:
        await bot.delete_message(cid, akhir)
    return gagal


@pribadi
async def hapuspost(update, ctx):
    jumlah = int(ctx.args[0]) if ctx.args and ctx.args[0].isdecimal() else 0
    if not 1 <= jumlah <= MAKS_ANGKA:
        return await bantuan(update, "hapuspost")
    cid = await _channel_aktif(update)
    if not cid:
        return
    gagal = await bersihkan_channel(ctx.bot, cid, jumlah)
    hasil = [f"Pembersihan {jumlah} posting terakhir di <b>{judul(cid)}</b> telah selesai."]
    if gagal:
        hasil.append("Sebagian posting tidak dapat dihapus karena dibatasi oleh Telegram.")
    await balas(update, "🗑 POSTING DIHAPUS", *hasil)


@pribadi
async def hapussemuapost(update, ctx):
    cid = await _channel_aktif(update)
    if not cid:
        return
    batas = int(time.time()) + BATAS_KONFIRMASI
    await update.effective_message.reply_text(
        kartu("⚠️ KONFIRMASI HAPUS SEMUA POSTING",
              f"Seluruh posting di <b>{judul(cid)}</b> akan dihapus.",
              "<b>Tindakan ini tidak dapat dibatalkan.</b>",
              f"Konfirmasi berlaku selama {BATAS_KONFIRMASI} detik."),
        reply_markup=InlineKeyboardMarkup([[
            Btn("✅ Ya, Hapus Semua", callback_data=f"c:hapus:{cid}:{batas}"),
            Btn("✖️ Batal", callback_data="c:batal")]]))


async def klik_channel(update, ctx):
    q = update.callback_query
    uid = q.from_user.id
    if uid not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    aksi, *arg = q.data.split(":")[1:]
    if aksi == "hapus" and time.time() > int(arg[1]):
        return await q.answer("Waktu konfirmasi telah berakhir. Silakan kirim ulang perintah.",
                              show_alert=True)
    await q.answer()
    try:
        if aksi == "batal":
            await q.edit_message_text(kartu("✖️ DIBATALKAN", "Tidak ada posting yang dihapus."))
        elif aksi == "hapus":
            # hilangkan tombol lebih dulu agar tidak ditekan dua kali
            await q.edit_message_text(kartu("⏳ MEMBERSIHKAN", "Proses sedang berlangsung. Mohon menunggu."))
            gagal = await bersihkan_channel(ctx.bot, int(arg[0]), MAKS_RENTANG)
            hasil = [f"Posting di <b>{judul(arg[0])}</b> telah dibersihkan."]
            if gagal:
                hasil.append("Sebagian posting lama tidak dapat dihapus karena dibatasi oleh Telegram.")
            await q.edit_message_text(kartu("🧹 PEMBERSIHAN SELESAI", *hasil))
    except TelegramError as e:
        if "not modified" in e.message.lower():  # tombol ditekan dua kali
            return
        log.warning("Aksi channel gagal: %s", e.message)
        await q.edit_message_text(kartu("❌ GAGAL", esc(e.message)))


async def status_bot(update, ctx):
    """Bot diangkat admin atau dikeluarkan dari grup/channel target."""
    from app import otomatis  # di sini agar impor tidak berputar
    cm = update.my_chat_member
    chat, status = cm.chat, cm.new_chat_member.status
    if not otomatis.cocok(chat):
        return
    if status in ("left", "kicked") or (chat.type == "channel" and status != "administrator"):
        gudang = data["channel"] if chat.type == "channel" else jarak.simpanan["grup"]
        if gudang.pop(str(chat.id), None) is not None:
            (simpan_data if chat.type == "channel" else jarak.simpan)()
        return
    await otomatis.kenali(ctx, chat)
