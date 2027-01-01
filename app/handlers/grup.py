"""Perintah /grup: pilih grup yang dikendalikan dari chat pribadi."""
from app import jarak
from app.utils import balas, kartu, owner


@owner
async def pilih_grup(update, ctx):
    if update.effective_chat.type != "private":
        return await balas(update, "ℹ️ INFORMASI", "Perintah ini digunakan di chat pribadi dengan bot.")
    await jarak.daftar_grup(ctx)
    if not jarak.simpanan["grup"]:
        return await balas(update, "👥 DAFTAR GRUP", "Belum ada grup yang dikenali.",
                           "Jadikan bot admin di grup, kirim satu pesan di sana, lalu ulangi /grup.")
    await update.effective_message.reply_text(
        kartu("👥 PILIH GRUP", "Perintah grup dari chat pribadi berlaku untuk grup bertanda ✅."),
        reply_markup=jarak.tombol(update.effective_user.id))
