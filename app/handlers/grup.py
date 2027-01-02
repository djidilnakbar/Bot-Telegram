"""Perintah /grup dan /tambahgrup: daftar grup yang dikendalikan dari chat pribadi."""
import re

from telegram.error import TelegramError

from app.config import OWNERS
from app import jarak
from app.utils import balas, bantuan, esc, kartu, owner, tandai_gagal

# tautan pesan (publik/privat), @username, atau ID grup
RE_ALAMAT = re.compile(
    r"^(?:(?:https?://)?(?:t|telegram)\.me/(?:c/(\d+)|([A-Za-z]\w{3,31}))(?:[/?]\S*)?"
    r"|@([A-Za-z]\w{3,31})|(-\d{5,}))$", re.I)


def alamat_grup(teks):
    cocok = RE_ALAMAT.match(teks.strip())
    if not cocok:
        return None
    privat, publik, nama_pengguna, nomor = cocok.groups()
    if privat:
        return int(f"-100{privat}")
    return int(nomor) if nomor else f"@{publik or nama_pengguna}"


@owner
async def pilih_grup(update, ctx):
    if update.effective_chat.type != "private":
        jarak.pulihkan(update.effective_chat)
        return await balas(update, "ℹ️ INFORMASI", "Perintah ini digunakan di chat pribadi dengan bot.")
    await jarak.daftar_grup(ctx)
    if not jarak.simpanan["grup"]:
        isi = ("👥 DAFTAR GRUP", "Belum ada grup yang terdaftar.",
               "Bila bot <b>sudah menjadi admin</b>, tekan <b>Daftarkan lewat Tautan</b>, "
               "lalu tempel tautan salah satu pesan dari grup tersebut.",
               "Bila belum, tekan <b>Tambahkan Bot ke Grup</b>.")
    else:
        isi = jarak.TEKS_PILIH
    await update.effective_message.reply_text(
        kartu(*isi), reply_markup=jarak.tombol(update.effective_user.id))


@owner
async def tambah_grup(update, ctx):
    """Daftarkan grup secara manual, tanpa menunggu pesan dari grup."""
    msg = update.effective_message
    if update.effective_chat.type != "private":
        jarak.pulihkan(update.effective_chat)
        return await balas(update, "✅ GRUP TERDAFTAR", f"<b>{esc(update.effective_chat.title)}</b>")
    tujuan = alamat_grup(ctx.args[0]) if len(ctx.args) == 1 else None
    if tujuan is None:
        return await bantuan(update, "tambahgrup")

    async def gagal(judul, isi):
        tandai_gagal(msg)
        await balas(update, judul, isi)

    try:
        chat = await ctx.bot.get_chat(tujuan)
        if chat.type not in ("group", "supergroup"):
            return await gagal("ℹ️ BUKAN GRUP", "Alamat tersebut bukan grup.")
        saya = await ctx.bot.get_chat_member(chat.id, ctx.bot.id)
    except TelegramError as e:
        return await gagal("❌ GRUP TIDAK DAPAT DIAKSES",
                           f"Pastikan <b>@{esc(ctx.bot.username)}</b> (bot ini, bukan bot lain) "
                           f"sudah berada di grup tersebut.\n\nKeterangan: <code>{esc(e.message)}</code>")
    if saya.status in ("left", "kicked"):
        return await gagal("❌ BOT BELUM BERGABUNG",
                           f"<b>@{esc(ctx.bot.username)}</b> belum menjadi anggota grup tersebut.")
    jarak.pulihkan(chat)
    catatan = ("Status bot: admin ✅" if saya.status == "administrator"
               else "⚠️ Bot belum menjadi admin, sehingga moderasi belum dapat berjalan.")
    await balas(update, "✅ GRUP TERDAFTAR", f"<b>{esc(chat.title)}</b>", catatan,
                "Buka /grup lalu tekan nama grup untuk memilihnya.")


async def status_bot(update, ctx):
    """Catat grup saat bot dimasukkan."""
    cm = update.my_chat_member
    if (cm.chat.type != "channel" and cm.old_chat_member.status in ("left", "kicked")
            and cm.new_chat_member.status in ("member", "administrator")):
        if cm.from_user.id in OWNERS:  # owner memasukkan bot: masuk daftar lagi
            jarak.pulihkan(cm.chat)
        else:
            jarak.daftarkan(cm.chat)
