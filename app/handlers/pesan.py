"""Pengumuman dan sematan."""
from app.utils import bantuan, balas, esc, isi_perintah, kartu, owner

@owner(hanya_grup=True)
async def pengumuman(update, ctx):
    msg = update.effective_message
    r = msg.reply_to_message
    teks = isi_perintah(msg) or (r and (r.text or r.caption))
    if not teks:
        return await bantuan(update, "pengumuman")
    kirim = await update.effective_chat.send_message(kartu("📢 PENGUMUMAN", esc(teks)))
    await kirim.pin()


@owner(hanya_grup=True)
async def sematkan(update, ctx):
    cmd = update.effective_message.text.split()[0][1:].split("@")[0].lower()
    chat, r = update.effective_chat, update.effective_message.reply_to_message
    if cmd == "unpinall":
        await chat.unpin_all_messages()
    elif cmd == "unpin":
        await chat.unpin_message(r.message_id if r else None)
    elif r:
        await r.pin()
    else:
        return await bantuan(update, "pin")
    if cmd == "pin":
        await balas(update, "📌 PESAN DISEMATKAN", "Pesan telah berhasil disematkan.")
    else:
        await balas(update, "📍 SEMATAN DILEPAS", "Sematan grup telah berhasil diperbarui.")
