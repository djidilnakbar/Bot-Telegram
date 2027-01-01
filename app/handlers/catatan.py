"""Catatan grup."""
from app.database import grup, save
from app.utils import bantuan, balas, esc, isi_perintah, owner

def urai(update):
    """Kembalikan (judul, isi). Isi selalu disimpan utuh, termasuk baris baru."""
    msg = update.effective_message
    teks = isi_perintah(msg).strip()
    r = msg.reply_to_message
    dari_balasan = r and (r.text or r.caption)
    if "|" in teks:  # judul lebih dari satu kata
        judul, isi = teks.split("|", 1)
    else:
        bagian = teks.split(maxsplit=1)
        judul = bagian[0] if bagian else ""
        isi = bagian[1] if len(bagian) > 1 else ""
    return " ".join(judul.split()).lower(), isi.strip() or dari_balasan or ""


@owner
async def simpan(update, ctx):
    judul, isi = urai(update)
    if not judul or not isi:
        return await bantuan(update, "simpan")
    if len(judul) > 50 or len(isi) > 3500:
        return await balas(update, "ℹ️ INFO", "Judul maksimal 50 karakter, isi maksimal 3500 karakter.")
    grup(update.effective_chat.id)["catatan"][judul] = isi
    save()
    # konfirmasi singkat; isi lengkap dibaca lewat /lihat
    await update.effective_message.reply_text(
        f"✅ <b>{esc(judul.upper())}</b> tersimpan.\n\nBaca: <code>/lihat {esc(judul)}</code>")


@owner
async def catatan(update, ctx):
    semua = grup(update.effective_chat.id)["catatan"]
    if not semua:
        return await balas(update, "🗒 DAFTAR CATATAN", "Belum ada catatan.")
    halaman, panjang = [], 0
    for judul, isi in semua.items():  # pecah agar tidak melebihi batas Telegram
        if halaman and panjang + len(isi) > 3500:
            await balas(update, "🗒 DAFTAR CATATAN", *halaman)
            halaman, panjang = [], 0
        halaman.append(f"📌 <b>{esc(judul.upper())}</b>\n{esc(isi)}")
        panjang += len(judul) + len(isi) + 10
    await balas(update, "🗒 DAFTAR CATATAN", *halaman)


@owner
async def lihat(update, ctx):
    k = " ".join(ctx.args).lower()  # judul boleh lebih dari satu kata
    isi = grup(update.effective_chat.id)["catatan"].get(k)
    await balas(update, f"🗒 {esc(k.upper())}", esc(isi) if isi else "Catatan tidak ditemukan.")


@owner
async def hapuscatatan(update, ctx):
    ada = grup(update.effective_chat.id)["catatan"].pop(" ".join(ctx.args).lower(), None)
    save()
    await balas(update, "🗒 CATATAN", "Dihapus." if ada else "Catatan tidak ditemukan.")
