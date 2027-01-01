"""Balas pesan memakai tautan ("Salin Tautan"), khusus owner dan khusus chat pribadi.

Alur: owner menempel tautan pesan -> bot meminta jawaban -> jawaban dikirim
sebagai balasan pada pesan tersebut di grup atau channel tujuan.
Tautan dan jawaban juga boleh dikirim sekaligus dalam satu pesan.
"""
import json
import re
from types import SimpleNamespace

from telegram import (ForceReply, InlineKeyboardButton as Btn, InlineKeyboardMarkup,
                      LinkPreviewOptions, MessageEntity, ReplyParameters)
from telegram.error import TelegramError

from app import riwayat
from app.antiganda import baru_saja, catat
from app.config import OWNERS, ROOT, log
from app.utils import esc, kartu

BERKAS = ROOT / "tautan.json"
MAKS_ANTRE = 100

# t.me/c/123/45, t.me/nama/45, dengan atau tanpa nomor topik dan parameter
RE_TAUTAN = re.compile(
    r"^\s*(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/"
    r"(?:c/(?P<internal>\d+)|(?P<username>[A-Za-z][A-Za-z0-9_]{3,31}))"
    r"(?:/(?P<topik>\d+))?/(?P<pesan>\d+)/?(?:\?(?P<param>[^\s#]*))?(?=\s|$)", re.I)

PANDUAN_BALAS = (
    "<b>1.</b> Di grup atau channel, tekan pesan yang dituju lalu pilih <b>Salin Tautan</b>.",
    "<b>2.</b> Tempel tautannya di chat pribadi ini.",
    "<b>3.</b> Kirim jawaban Anda: teks, foto, video, stiker, suara, atau berkas.",
    "<b>Cara cepat</b>, sekali kirim:\n<code>https://t.me/namagrup/123 Terima kasih.</code>",
    "<i>Bot wajib berada di grup tujuan. Pada channel, bot wajib menjadi admin.</i>",
)

try:
    antre = json.loads(BERKAS.read_text("utf-8"))  # "chat:pesan_tanya" -> tujuan
except (OSError, ValueError):
    antre = {}
_album_ditolak = set()


class Gagal(Exception):
    """Alasan yang aman ditampilkan kepada owner."""


def simpan():
    for kunci in list(antre)[:-MAKS_ANTRE]:
        del antre[kunci]
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(antre), "utf-8")
    tmp.replace(BERKAS)


def urai(teks):
    """Kembalikan (data tautan, posisi awal jawaban) atau None."""
    m = RE_TAUTAN.match(teks or "")
    if not m:
        return None
    param = dict(p.partition("=")[::2] for p in (m["param"] or "").split("&") if p)
    topik = m["topik"] or param.get("thread") or param.get("topic")
    komentar = param.get("comment", "")
    awal = len(teks) - len(teks[m.end():].lstrip())
    return {"chat": int(f"-100{m['internal']}") if m["internal"] else f"@{m['username']}",
            "pesan": int(m["pesan"]),
            "topik": int(topik) if topik and topik.isdigit() else None,
            "komentar": int(komentar) if komentar.isdigit() else None}, awal


async def periksa(bot, data):
    """Pastikan bot boleh mengirim ke tujuan; kembalikan tujuan yang siap dipakai."""
    try:
        chat = await bot.get_chat(data["chat"])
        pesan = data["pesan"]
        topik = data["topik"]
        if data["komentar"]:  # tautan komentar menunjuk pesan di grup diskusi
            if not chat.linked_chat_id:
                raise Gagal("Grup diskusi untuk komentar ini tidak ditemukan.")
            chat = await bot.get_chat(chat.linked_chat_id)
            pesan, topik = data["komentar"], None
        if chat.type not in ("group", "supergroup", "channel"):
            raise Gagal("Tautan ini bukan pesan grup atau channel.")
        anggota = await bot.get_chat_member(chat.id, bot.id)
    except TelegramError as e:
        log.info("Tujuan tautan tidak terjangkau: %s", e.message)
        raise Gagal("Tujuan tidak dapat diakses. Pastikan bot sudah berada di grup "
                    "atau channel tersebut.") from e
    if anggota.status in ("left", "kicked"):
        raise Gagal("Bot belum berada di grup atau channel tersebut.")
    if chat.type == "channel" and not (anggota.status == "administrator" and anggota.can_post_messages):
        raise Gagal("Bot harus menjadi admin channel dengan izin mengirim pesan.")
    if anggota.status == "restricted" and not anggota.can_send_messages:
        raise Gagal("Bot sedang dibatasi mengirim pesan di grup tersebut.")
    return {"chat": chat.id, "pesan": pesan, "judul": chat.title, "jenis": chat.type,
            "topik": topik if chat.is_forum else None}


def url_pesan(chat_id, pesan, topik=None):
    tengah = f"{topik}/" if topik else ""
    return f"https://t.me/c/{str(chat_id)[4:]}/{tengah}{pesan}"


def _kartu_tujuan(tujuan):
    ikon = "📢 Channel" if tujuan["jenis"] == "channel" else "👥 Grup"
    return f"{ikon}: <b>{esc(tujuan['judul'])}</b>\n💬 Pesan: <code>#{tujuan['pesan']}</code>"


async def tanyakan(chat, tujuan, catatan_galat=None):
    baris = [f"⚠️ <b>{esc(catatan_galat)}</b>"] if catatan_galat else []
    tanya = await chat.send_message(
        kartu("↩️ BALAS PESAN", *baris, _kartu_tujuan(tujuan),
              "<b>Balas pesan ini</b> dengan jawaban Anda."),
        reply_markup=ForceReply(input_field_placeholder="Tulis balasan…"))
    antre[f"{chat.id}:{tanya.message_id}"] = tujuan
    simpan()


async def kirim(ctx, msg, tujuan, teks=None, entities=()):
    """Kirim balasan ke tujuan. Tanpa `teks`, pesan owner disalin utuh (termasuk media)."""
    balasan = ReplyParameters(tujuan["pesan"], allow_sending_without_reply=False)
    opsi = {"reply_parameters": balasan, "message_thread_id": tujuan["topik"]}
    try:
        if teks is None:
            hasil = await ctx.bot.copy_message(tujuan["chat"], msg.chat_id, msg.message_id, **opsi)
        else:
            hasil = await ctx.bot.send_message(
                tujuan["chat"], teks, entities=entities, parse_mode=None,
                link_preview_options=LinkPreviewOptions(is_disabled=False), **opsi)
    except TelegramError as e:
        log.warning("Balasan tautan gagal di %s: %s", tujuan["chat"], e.message)
        pesan = e.message.lower()
        if "repl" in pesan and "not found" in pesan:
            raise Gagal("Pesan yang dituju tidak ditemukan. Kemungkinan sudah dihapus.") from e
        if "can't be copied" in pesan or "message to copy" in pesan:
            raise Gagal("Jenis pesan ini tidak dapat disalin. Kirim dalam bentuk lain.") from e
        raise Gagal(f"Telegram menolak pengiriman: {e.message}") from e

    if tujuan["jenis"] != "channel":  # agar ikut terjangkau fitur hapus pesan
        riwayat.catat(SimpleNamespace(
            chat_id=tujuan["chat"], message_id=hasil.message_id, sender_chat=None,
            from_user=SimpleNamespace(id=ctx.bot.id), date=msg.date, media_group_id=None,
            is_topic_message=bool(tujuan["topik"]), message_thread_id=tujuan["topik"]))

    c, p = tujuan["chat"], tujuan["pesan"]
    baris = []
    if str(c).startswith("-100"):  # grup biasa tidak memiliki tautan pesan
        baris.append([Btn("🔗 Lihat Balasan", url=url_pesan(c, hasil.message_id, tujuan["topik"]))])
    baris.append([Btn("↩️ Balas Lagi", callback_data=f"b:lagi:{c}:{p}:{tujuan['topik'] or 0}"),
                  Btn("🗑 Hapus Balasan", callback_data=f"b:hapus:{c}:{hasil.message_id}")])
    await msg.reply_text(kartu("✅ BALASAN TERKIRIM", _kartu_tujuan(tujuan)),
                         reply_markup=InlineKeyboardMarkup(baris))


async def _proses_tautan(ctx, msg, data, awal):
    """Tautan yang sudah diurai: langsung kirim bila ada jawaban, jika tidak tanyakan."""
    try:
        tujuan = await periksa(ctx.bot, data)
        isi = msg.text[awal:]
        if not isi:
            return await tanyakan(msg.chat, tujuan)
        # offset format Telegram dihitung dalam satuan UTF-16
        geser = len(msg.text[:awal].encode("utf-16-le")) // 2
        entities = [MessageEntity(e.type, e.offset - geser, e.length, url=e.url, user=e.user,
                                  language=e.language, custom_emoji_id=e.custom_emoji_id)
                    for e in msg.entities if e.offset >= geser]
        await kirim(ctx, msg, tujuan, isi, entities)
    except Gagal as e:
        await msg.reply_text(kartu("❌ BALASAN TIDAK TERKIRIM", esc(e)))


def _owner_pribadi(update):
    user, chat = update.effective_user, update.effective_chat
    return bool(update.message and user and user.id in OWNERS and chat.type == "private")


async def terima_tautan(update, ctx):
    """Pesan pribadi yang diawali tautan pesan."""
    msg = update.message
    # balasan atas pertanyaan bot ditangani oleh pemroses isian masing-masing
    if not _owner_pribadi(update) or msg.reply_to_message:
        return
    hasil = urai(msg.text)
    if hasil:
        await _proses_tautan(ctx, msg, *hasil)


async def terima_jawaban(update, ctx):
    """Balasan owner atas pertanyaan "BALAS PESAN"."""
    msg = update.message
    if not _owner_pribadi(update) or not msg.reply_to_message:
        return
    kunci = f"{msg.chat_id}:{msg.reply_to_message.message_id}"
    if kunci not in antre:
        return
    if msg.media_group_id:  # album tiba sebagai beberapa pesan terpisah
        if msg.media_group_id not in _album_ditolak:
            _album_ditolak.add(msg.media_group_id)
            await msg.reply_text(kartu("ℹ️ ALBUM BELUM DIDUKUNG",
                                       "Balas pertanyaan tadi dengan satu foto atau video saja."))
        return
    tujuan = antre.pop(kunci)  # diambil lebih dulu agar tidak terkirim dua kali
    try:
        await kirim(ctx, msg, tujuan)
        simpan()
    except Gagal as e:
        await tanyakan(msg.chat, tujuan, str(e))


async def balas_tautan(update, ctx):
    """Perintah /balas [tautan] [jawaban]."""
    msg, user = update.message, update.effective_user
    if not user or user.id not in OWNERS:
        return
    if update.effective_chat.type != "private":
        return await msg.reply_text(kartu(
            "ℹ️ INFORMASI", "Fitur balas lewat tautan hanya tersedia di chat pribadi dengan bot."))
    awal = len(msg.text) - len(msg.text.split(maxsplit=1)[1]) if len(msg.text.split()) > 1 else None
    hasil = urai(msg.text[awal:]) if awal else None
    if not hasil:
        return await msg.reply_text(kartu("↩️ BALAS LEWAT TAUTAN", *PANDUAN_BALAS))
    data, mulai = hasil
    await _proses_tautan(ctx, msg, data, awal + mulai)


async def klik_tautan(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    if update.effective_chat.type != "private":
        return await q.answer()
    _, aksi, cid, mid, *sisa = q.data.split(":")
    cid, mid = int(cid), int(mid)
    kunci = ("balas", q.from_user.id, q.data)
    if baru_saja(kunci):
        return await q.answer()
    catat(kunci)
    if aksi == "lagi":
        try:
            tujuan = await periksa(ctx.bot, {"chat": cid, "pesan": mid, "komentar": None,
                                             "topik": int(sisa[0]) or None})
        except Gagal as e:
            return await q.answer(str(e)[:200], show_alert=True)
        await q.answer()
        return await tanyakan(update.effective_chat, tujuan)
    try:
        await ctx.bot.delete_message(cid, mid)
    except TelegramError as e:
        return await q.answer(f"Gagal menghapus: {e.message}"[:200], show_alert=True)
    riwayat.buang(cid, [mid])
    await q.answer("✅ Balasan dihapus")
    await q.edit_message_text(kartu("🗑 BALASAN DIHAPUS", "Balasan sudah dihapus dari tujuan."))
