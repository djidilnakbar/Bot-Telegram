"""Hapus satu pesan, sejumlah pesan, atau bersihkan chat."""
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS
from app.handlers.moderasi import hapus_pesan
from app.utils import balas, bantuan, kartu, owner

MAKS = 1000  # batas pesan sekali pembersihan


async def bersihkan_rentang(bot, chat_id, awal, akhir):
    """Hapus dari yang terbaru, per 100 pesan (batas Telegram)."""
    ids = list(range(akhir, max(awal, akhir - MAKS + 1, 1) - 1, -1))
    for i in range(0, len(ids), 100):
        try:
            await bot.delete_messages(chat_id, sorted(ids[i:i + 100]))
        except TelegramError:
            return i > 0  # sisanya terlalu lama untuk dihapus
    return True


async def lapor(ctx, chat_id, teks):
    """Laporan singkat yang terhapus sendiri agar chat tetap bersih."""
    kirim = await ctx.bot.send_message(chat_id, kartu("🧹 PEMBERSIHAN", teks))
    ctx.job_queue.run_once(hapus_pesan, 5, data=(chat_id, [kirim.message_id]))


@owner(hanya_grup=True)
async def hapus(update, ctx):
    msg, r = update.effective_message, update.effective_message.reply_to_message
    if ctx.args:  # /hapus 20
        if not ctx.args[0].isdigit() or not 1 <= int(ctx.args[0]) <= MAKS:
            return await balas(update, "ℹ️ INFO", f"Jumlah harus 1 sampai {MAKS}.")
        awal = msg.message_id - int(ctx.args[0])
        if not await bersihkan_rentang(ctx.bot, msg.chat_id, awal, msg.message_id):
            return await balas(update, "❌ GAGAL", "Pesan tidak dapat dihapus. Periksa izin bot.")
        await lapor(ctx, msg.chat_id, "Pesan terbaru telah dibersihkan.")
    elif r and not r.forum_topic_created:  # balas pesan
        await ctx.bot.delete_messages(msg.chat_id, [r.message_id, msg.message_id])
    else:
        await bantuan(update, "hapus")


@owner(hanya_grup=True)
async def hapussemua(update, ctx):
    msg, r = update.effective_message, update.effective_message.reply_to_message
    awal = r.message_id if r and not r.forum_topic_created else 0
    cakupan = "sejak pesan yang dibalas" if awal else f"hingga {MAKS} pesan terakhir"
    tombol = InlineKeyboardMarkup([[
        Btn("✅ Ya, hapus", callback_data=f"h:{awal}:{msg.message_id}"),
        Btn("❌ Batal", callback_data="h:batal"),
    ]])
    await msg.reply_text(kartu("⚠️ KONFIRMASI", f"Hapus semua pesan {cakupan}?",
                               "Tindakan ini tidak dapat dibatalkan."), reply_markup=tombol)


async def klik_hapus(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("Akses ditolak.", show_alert=True)
    await q.answer()
    chat_id = q.message.chat.id
    try:
        await q.message.delete()
        if q.data == "h:batal":
            return
        awal, akhir = map(int, q.data.split(":")[1:])
        berhasil = await bersihkan_rentang(ctx.bot, chat_id, awal, akhir)
        await lapor(ctx, chat_id, "Chat telah dibersihkan." if berhasil
                    else "Gagal. Periksa izin hapus pesan pada bot.")
    except TelegramError as e:
        await ctx.bot.send_message(chat_id, kartu("❌ GAGAL", e.message))
