"""Catatan grup."""
from app.database import grup, save
from app.utils import bantuan, balas, esc, isi_perintah, owner

@owner
async def simpan(update, ctx):
    bagian = isi_perintah(update.effective_message).split(maxsplit=1)
    if len(bagian) < 2:
        return await bantuan(update, "simpan")
    if len(bagian[1]) > 3000:
        return await balas(update, "ℹ️ INFO", "Catatan maksimal 3000 karakter.")
    grup(update.effective_chat.id)["catatan"][bagian[0].lower()] = bagian[1]
    save()
    await balas(update, "✅ CATATAN DISIMPAN", esc(bagian[0].lower()))


@owner
async def catatan(update, ctx):
    c = grup(update.effective_chat.id)["catatan"]
    await balas(update, "🗒 DAFTAR CATATAN", *([f"• {esc(k)}" for k in c] or ["Belum ada catatan."]))


@owner
async def lihat(update, ctx):
    k = " ".join(ctx.args).lower()
    isi = grup(update.effective_chat.id)["catatan"].get(k)
    await balas(update, f"🗒 {esc(k.upper())}", esc(isi) if isi else "Catatan tidak ditemukan.")


@owner
async def hapuscatatan(update, ctx):
    ada = grup(update.effective_chat.id)["catatan"].pop(" ".join(ctx.args).lower(), None)
    save()
    await balas(update, "🗒 CATATAN", "Dihapus." if ada else "Catatan tidak ditemukan.")
