"""Hapus pesan: satu pesan, sejumlah pesan, sejak pesan tertentu, per anggota, atau semua."""
import asyncio
import time

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import BadRequest, RetryAfter, TelegramError

from app import riwayat
from app.config import OWNERS, log
from app.handlers.pengguna import cari_target
from app.utils import bantuan, esc, kartu, owner, tandai_gagal

MAKS_ANGKA = 1000      # batas /hapus <jumlah>
MAKS_RENTANG = 20000   # batas pesan sekali pembersihan
MAKS_GAGAL = 5         # berhenti setelah sekian kelompok berturut-turut ditolak Telegram
JEDA_LAPORAN = 5       # detik sebelum laporan dihapus
BATAS_KONFIRMASI = 60  # detik


async def hapus_pesan(ctx):
    chat_id, ids = ctx.job.data
    try:
        await ctx.bot.delete_messages(chat_id, ids)
        riwayat.buang(chat_id, ids)
    except TelegramError as e:
        log.warning("Gagal menghapus di %s: %s", chat_id, e.message)



async def rekam_pesan(update, ctx):
    riwayat.catat(update.effective_message)


async def simpan_riwayat(ctx):
    riwayat.simpan()


async def _hapus(bot, chat_id, ids):
    """Hapus satu kelompok (maks. 100). Kembalikan (berhasil, gagal) berupa daftar ID."""
    while True:
        try:
            await bot.delete_messages(chat_id, ids)
            return ids, []
        except RetryAfter as e:
            jeda = e.retry_after
            await asyncio.sleep(getattr(jeda, "total_seconds", lambda: jeda)() + 1)
        except BadRequest as e:
            if len(ids) == 1:
                log.debug("Pesan %s tidak bisa dihapus: %s", ids[0], e.message)
                return [], ids
            tengah = len(ids) // 2  # pisahkan agar satu pesan lama tidak menggagalkan semuanya
            a = await _hapus(bot, chat_id, ids[:tengah])  # separuh yang lebih baru
            if not a[0] and tengah >= 8:  # semuanya terlalu lama, sisanya lebih lama lagi
                return [], ids
            b = await _hapus(bot, chat_id, ids[tengah:])
            return a[0] + b[0], a[1] + b[1]


async def hapus_banyak(bot, chat_id, ids):
    """Hapus dari yang terbaru. Kembalikan (jumlah tercatat terhapus, jumlah gagal)."""
    ids = sorted(set(ids), reverse=True)[:MAKS_RENTANG]
    tercatat = set(riwayat.daftar(chat_id))
    terhapus, gagal, beruntun = 0, 0, 0
    for n in range(0, len(ids), 100):
        berhasil, tidak = await _hapus(bot, chat_id, ids[n:n + 100])
        riwayat.buang(chat_id, berhasil)
        terhapus += len(tercatat.intersection(berhasil))
        gagal += len(tidak)
        beruntun = 0 if berhasil else beruntun + 1
        if beruntun >= MAKS_GAGAL:  # pesan yang lebih lama juga pasti ditolak
            gagal += len(ids[n + 100:])
            break
    return terhapus, gagal


async def lapor(ctx, chat_id, topik, judul, *baris):
    """Kirim laporan singkat yang menghapus dirinya sendiri."""
    kirim = await ctx.bot.send_message(chat_id, kartu(judul, *baris), message_thread_id=topik)
    ctx.job_queue.run_once(hapus_pesan, JEDA_LAPORAN, data=(chat_id, [kirim.message_id]))


async def _boleh_hapus(ctx, chat_id, topik):
    saya = await ctx.bot.get_chat_member(chat_id, ctx.bot.id)
    if getattr(saya, "can_delete_messages", False):
        return True
    await lapor(ctx, chat_id, topik, "❌ IZIN BELUM LENGKAP",
                "Mohon jadikan bot sebagai admin dengan izin <b>Hapus pesan</b>, lalu ulangi perintah.")
    return False


def _dibalas(msg):
    r = msg.reply_to_message
    return None if not r or r.forum_topic_created else r


def _terlalu_lama(msg):
    return time.time() - msg.date.timestamp() >= riwayat.UMUR


async def _selesai(ctx, msg, ids, judul, *baris):
    """Hapus daftar pesan beserta perintahnya, lalu laporkan hasilnya."""
    riwayat.buang(msg.chat_id, [msg.message_id])  # perintah tidak ikut dihitung
    terhapus, gagal = await hapus_banyak(ctx.bot, msg.chat_id, [*ids, msg.message_id])
    hasil = [*baris, f"Pesan anggota tercatat yang dihapus: <b>{terhapus}</b>"]
    if gagal:
        hasil.append(f"Tidak dapat dihapus: <b>{gagal}</b> (lebih dari 48 jam atau dilindungi Telegram).")
    await lapor(ctx, msg.chat_id, riwayat.topik(msg), judul, *hasil)


@owner(hanya_grup=True)
async def hapus(update, ctx):
    """/hapus (balas pesan) atau /hapus <jumlah>."""
    msg, r = update.effective_message, _dibalas(update.effective_message)
    chat_id, catatan = msg.chat_id, riwayat.daftar(msg.chat_id)
    jumlah = int(ctx.args[0]) if ctx.args and ctx.args[0].isdecimal() else 0
    if not r and not 1 <= jumlah <= MAKS_ANGKA:
        return await bantuan(update, "hapus")
    if not await _boleh_hapus(ctx, chat_id, riwayat.topik(msg)):
        return tandai_gagal(msg)

    if r:  # satu pesan (beserta seluruh isi albumnya), tanpa laporan
        ids = [r.message_id]
        if r.media_group_id:
            ids += [i for i, v in catatan.items() if v[3] == r.media_group_id]
        _, gagal = await hapus_banyak(ctx.bot, chat_id, [*ids, msg.message_id])
        if gagal:
            await lapor(ctx, chat_id, riwayat.topik(msg), "❌ GAGAL",
                        "Pesan tidak dapat dihapus karena dibatasi oleh Telegram, umumnya akibat usia pesan melebihi 48 jam.")
        return

    t = riwayat.topik(msg)
    terakhir = sorted((i for i, v in catatan.items() if i < msg.message_id and v[2] == t),
                      reverse=True)[:jumlah]
    if msg.chat.is_forum:  # hanya topik ini
        ids = terakhir
    else:  # rentang berurutan, agar balasan bot di sela-selanya ikut bersih
        awal = terakhir[-1] if len(terakhir) == jumlah else msg.message_id - jumlah
        ids = range(max(awal, 2), msg.message_id)
    await _selesai(ctx, msg, list(ids), "🗑 PESAN DIHAPUS", f"Permintaan: <b>{jumlah}</b> pesan terakhir.")


@owner(hanya_grup=True)
async def purge(update, ctx):
    """Balas sebuah pesan: hapus dari pesan itu sampai yang terbaru."""
    msg, r = update.effective_message, _dibalas(update.effective_message)
    if not r:
        return await bantuan(update, "purge")
    chat_id, t = msg.chat_id, riwayat.topik(msg)
    if not await _boleh_hapus(ctx, chat_id, t):
        return
    if _terlalu_lama(r):
        return await lapor(ctx, chat_id, t, "ℹ️ INFORMASI",
                           "Pesan tersebut telah berusia lebih dari 48 jam. Silakan balas pesan yang lebih baru.")
    if msg.chat.is_forum:
        ids = [i for i, v in riwayat.daftar(chat_id).items()
               if r.message_id <= i <= msg.message_id and v[2] == t] + [r.message_id]
    else:
        ids = range(r.message_id, msg.message_id)
    if len(ids) > MAKS_RENTANG:
        return await lapor(ctx, chat_id, t, "ℹ️ INFORMASI", f"Pembersihan dibatasi maksimal {MAKS_RENTANG} pesan dalam satu proses.")
    await _selesai(ctx, msg, list(ids), "🧹 PEMBERSIHAN SELESAI")


@owner(hanya_grup=True)
async def hapususer(update, ctx):
    """Hapus semua pesan tercatat milik satu anggota."""
    msg, r = update.effective_message, _dibalas(update.effective_message)
    if r and r.sender_chat and not ctx.args:  # pesan atas nama channel
        uid, label = r.sender_chat.id, esc(r.sender_chat.title)
    else:
        uid, user, _, pesan_gagal = await cari_target(update, ctx)
        if pesan_gagal:
            tandai_gagal(update.effective_message)
            return await lapor(ctx, msg.chat_id, riwayat.topik(msg), "ℹ️ INFORMASI", pesan_gagal)
        if not uid:
            return await bantuan(update, "hapususer")
        label = esc(user.full_name) if user else f"<code>{uid}</code>"
    if not await _boleh_hapus(ctx, msg.chat_id, riwayat.topik(msg)):
        return tandai_gagal(msg)
    ids = [i for i, v in riwayat.daftar(msg.chat_id).items() if v[0] == uid and i != msg.message_id]
    if r and not _terlalu_lama(r) and (r.sender_chat or r.from_user).id == uid:
        ids.append(r.message_id)
    await _selesai(ctx, msg, ids, "🗑 PESAN ANGGOTA DIHAPUS", f"Anggota: {label}")


@owner(hanya_grup=True)
async def hapussemua(update, ctx):
    """Minta konfirmasi sebelum membersihkan seluruh grup."""
    msg = update.effective_message
    if not await _boleh_hapus(ctx, msg.chat_id, riwayat.topik(msg)):
        return
    tombol = InlineKeyboardMarkup([[Btn("✅ Ya, Hapus Semua", callback_data="h:ya"),
                                    Btn("✖️ Batal", callback_data="h:batal")]])
    tanya = await ctx.bot.send_message(
        msg.chat_id, message_thread_id=riwayat.topik(msg), reply_markup=tombol,
        text=kartu("⚠️ KONFIRMASI HAPUS SEMUA",
                   "Seluruh pesan di grup ini akan dihapus, di semua topik (kecuali sematan terbaru).",
                   "<b>Tindakan ini tidak dapat dibatalkan.</b>",
                   f"Konfirmasi berlaku selama {BATAS_KONFIRMASI} detik."))
    ctx.chat_data.setdefault("konfirmasi", {})[tanya.message_id] = (
        update.effective_user.id, time.time() + BATAS_KONFIRMASI, msg.message_id)
    ctx.job_queue.run_once(hapus_pesan, BATAS_KONFIRMASI, data=(msg.chat_id, [tanya.message_id, msg.message_id]),
                           name=f"konfirmasi:{msg.chat_id}:{tanya.message_id}")


async def klik_hapus(update, ctx):
    q = update.callback_query
    tanya, chat_id = q.message, q.message.chat.id
    antre = ctx.chat_data.get("konfirmasi", {})
    data = antre.get(tanya.message_id)
    if q.from_user.id not in OWNERS or (data and q.from_user.id != data[0]):
        return await q.answer("🔒 AKSES TERBATAS\n\nMohon maaf, tombol ini hanya dapat digunakan oleh pengelola bot.", show_alert=True)
    if not data or time.time() > data[1]:
        return await q.answer("Waktu konfirmasi telah berakhir. Silakan kirim ulang perintah.", show_alert=True)
    del antre[tanya.message_id]  # cegah tombol ditekan dua kali
    for job in ctx.job_queue.get_jobs_by_name(f"konfirmasi:{chat_id}:{tanya.message_id}"):
        job.schedule_removal()
    await q.answer()
    try:
        if q.data != "h:ya":
            await q.edit_message_text(kartu("✖️ DIBATALKAN", "Permintaan dibatalkan. Tidak ada pesan yang dihapus."))
        else:
            await q.edit_message_text(kartu("⏳ MEMBERSIHKAN", "Proses pembersihan sedang berlangsung. Mohon menunggu."))
            riwayat.buang(chat_id, [data[2]])
            akhir = tanya.message_id
            sematan = (await ctx.bot.get_chat(chat_id)).pinned_message
            lewati = {akhir, sematan.message_id if sematan else 0}
            # semua ID, tidak bergantung pada catatan bot, jadi pesan sebelum bot aktif ikut dihapus
            ids = [i for i in range(max(2, akhir - MAKS_RENTANG), akhir) if i not in lewati]
            terhapus, _ = await hapus_banyak(ctx.bot, chat_id, ids)
            # laporan dikirim sebagai pesan BARU dan dibiarkan, agar grup tidak pernah kosong
            # (grup tanpa pesan bisa tampak hilang dari daftar chat)
            await ctx.bot.send_message(chat_id, message_thread_id=tanya.message_thread_id
                                       if tanya.is_topic_message else None, text=kartu(
                "🧹 PEMBERSIHAN SELESAI",
                "Riwayat percakapan telah dibersihkan. Grup dan seluruh anggota tetap aman.",
                f"Pesan anggota tercatat yang dihapus: <b>{terhapus}</b>",
                "<i>Bila masih ada pesan sangat lama yang tersisa, itu karena dibatasi oleh Telegram.</i>"))
    except TelegramError as e:
        log.warning("Hapus semua gagal di %s: %s", chat_id, e.message)
        await q.edit_message_text(kartu("❌ GAGAL", esc(e.message)))
    ctx.job_queue.run_once(hapus_pesan, JEDA_LAPORAN, data=(chat_id, [tanya.message_id, data[2]]))
