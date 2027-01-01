"""Balas pesan grup atau channel memakai "Salin Tautan", khusus owner di chat pribadi.

Cara pakai:
  1. Tempel tautan saja          -> bot meminta isi balasan (teks, foto, video, dll.).
  2. Tempel tautan lalu teks     -> balasan langsung dikirim.
  3. Foto/video berketerangan    -> keterangan diawali tautan, media dikirim sebagai balasan.
  4. /balas tautan               -> sambil membalas pesan yang ingin dikirim ulang.
"""
import json
import re
from types import SimpleNamespace
from urllib.parse import parse_qs

from telegram import ForceReply, MessageEntity, ReplyParameters
from telegram.error import TelegramError
from telegram.ext import filters

from app.config import OWNERS, ROOT, log
from app.handlers import channel as kanal
from app.handlers.menu import Pesan
from app.utils import balas, bantuan, esc, kartu, owner, tandai_gagal

_TAUTAN = (r"(?:https?://)?(?:www\.)?(?:t|telegram)\.me/(?:c/(\d+)|([A-Za-z]\w{3,31}))"
           r"/(\d+)(?:/(\d+))?/?(?:\?([^\s#]*))?(?=\s|$)")
# tautan harus berada di awal pesan, boleh didahului perintah /balas
RE_TAUTAN = re.compile(r"^\s*(?:/balas(?:@\w+)?\s+)?" + _TAUTAN, re.I)
RE_AWAL = re.compile(r"^\s*" + _TAUTAN, re.I)

# pesan diteruskan tidak diproses, agar tautan milik orang lain tidak terkirim tanpa sengaja
SARING_TAUTAN = (filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE & ~filters.COMMAND
                 & ~filters.REPLY & ~filters.FORWARDED
                 & (filters.Regex(RE_AWAL) | filters.CaptionRegex(RE_TAUTAN)))
SARING_ISI = (filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE & filters.REPLY
              & ~filters.COMMAND & ~filters.StatusUpdate.ALL)

PENANDA = "Balas pesan ini dengan isi balasan Anda"
BERKETERANGAN = ("photo", "video", "document", "audio", "animation", "voice")
MAKS_MENUNGGU = 100

# pertanyaan yang menunggu isi balasan, disimpan agar tetap berlaku setelah bot dimulai ulang
BERKAS = ROOT / "balasan.json"
try:
    menunggu = json.loads(BERKAS.read_text("utf-8"))
except (OSError, ValueError):
    menunggu = {}  # "chat:pesan" -> data tujuan


def simpan_menunggu():
    for kunci in list(menunggu)[:-MAKS_MENUNGGU]:
        del menunggu[kunci]
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(menunggu, ensure_ascii=False), "utf-8")
    tmp.replace(BERKAS)


class Ditolak(Exception):
    """Tujuan tidak dapat dipakai; pesannya ditampilkan ke owner."""


def _panjang(teks):
    """Panjang teks menurut Telegram (satuan UTF-16)."""
    return len(teks.encode("utf-16-le")) // 2


def potong(teks, entitas, mulai):
    """Ambil teks setelah posisi `mulai` beserta formatnya (tebal, miring, tautan, dll.)."""
    sisa = teks[mulai:].lstrip()
    lewat = _panjang(teks[:len(teks) - len(sisa)])
    sisa = sisa.rstrip()
    batas, hasil = _panjang(sisa), []
    for e in entitas or ():
        awal = max(e.offset - lewat, 0)
        akhir = min(e.offset + e.length - lewat, batas)
        if akhir > awal and e.type != "bot_command":
            hasil.append(MessageEntity(e.type, awal, akhir - awal, url=e.url, user=e.user,
                                       language=e.language, custom_emoji_id=e.custom_emoji_id))
    return sisa, hasil


def alasan(e):
    """Terjemahkan penolakan Telegram menjadi penjelasan yang mudah dipahami."""
    pesan = e.message.lower()
    if "repl" in pesan and "not found" in pesan:
        return "Pesan tujuan tidak ditemukan atau sudah dihapus."
    if "chat not found" in pesan:
        return "Grup atau channel tidak ditemukan. Pastikan bot sudah menjadi anggotanya."
    if any(k in pesan for k in ("not enough rights", "administrator rights", "forbidden", "not a member")):
        return "Bot tidak memiliki izin mengirim pesan di tempat tersebut."
    if "topic" in pesan and "closed" in pesan:
        return "Topik tujuan sedang ditutup."
    return esc(e.message)


async def cari_tujuan(bot, cocok):
    """Ubah hasil pencocokan tautan menjadi data tujuan yang sudah diperiksa."""
    privat, publik, satu, dua, kueri = cocok.groups()
    opsi = parse_qs(kueri or "")
    topik = int(satu) if dua else int(opsi.get("thread", [0])[0] or 0)
    nomor = int(dua or satu)
    chat = await bot.get_chat(int(f"-100{privat}") if privat else f"@{publik}")
    komentar = opsi.get("comment", [""])[0]
    if komentar.isdecimal():  # komentar posting channel berada di grup diskusinya
        if chat.type != "channel" or not chat.linked_chat_id:
            raise Ditolak("Grup diskusi untuk komentar tersebut tidak ditemukan.")
        chat = await bot.get_chat(chat.linked_chat_id)
        nomor, topik = int(komentar), 0
    if chat.type == "channel":
        if str(chat.id) not in kanal.data["channel"]:
            raise Ditolak("Channel ini belum terdaftar. Daftarkan dahulu melalui "
                          "<code>/tambahchannel</code>.")
    elif chat.type in ("group", "supergroup"):
        saya = await bot.get_chat_member(chat.id, bot.id)
        if saya.status in ("left", "kicked"):
            raise Ditolak("Bot belum menjadi anggota grup tersebut.")
    else:
        raise Ditolak("Tautan tersebut bukan pesan grup atau channel.")
    return {"cid": chat.id, "nomor": nomor, "judul": chat.title,
            "jenis": chat.type, "nama": chat.username,
            "topik": topik if getattr(chat, "is_forum", False) and topik > 1 else None}


async def kirim_balasan(bot, t, sumber, mulai=0):
    """Kirim isi `sumber` sebagai balasan atas pesan tujuan. Kembalikan ID pesan baru."""
    umum = {"reply_parameters": ReplyParameters(message_id=t["nomor"])}
    if t["topik"]:
        umum["message_thread_id"] = t["topik"]
    tanda = kanal.data.get("tanda", {}).get(str(t["cid"])) if t["jenis"] == "channel" else None
    if sumber.text:
        teks, entitas = potong(sumber.text, sumber.entities, mulai)
        if tanda:
            teks = f"{teks}\n\n{tanda}"
        return (await bot.send_message(t["cid"], teks, entities=entitas,
                                       parse_mode=None, **umum)).message_id
    media = any(getattr(sumber, jenis, None) for jenis in BERKETERANGAN)
    if media and (mulai or tanda):  # keterangan perlu diubah
        teks, entitas = potong(sumber.caption or "", sumber.caption_entities, mulai)
        if tanda:
            teks = f"{teks}\n\n{tanda}".strip()
        umum.update(caption=teks, caption_entities=entitas, parse_mode=None)
    return (await bot.copy_message(t["cid"], sumber.chat_id, sumber.message_id, **umum)).message_id


async def _kirim_dan_lapor(update, ctx, t, sumber, mulai=0):
    try:
        nomor = await kirim_balasan(ctx.bot, t, sumber, mulai)
    except TelegramError as e:
        log.warning("Balasan lewat tautan gagal: %s", e.message)
        tandai_gagal(update.effective_message)
        await balas(update, "❌ BALASAN GAGAL", alasan(e))
        return False
    alamat = t["nama"] or f"c/{str(t['cid']).removeprefix('-100')}"
    await balas(update, "✅ BALASAN TERKIRIM", f"Tujuan: <b>{esc(t['judul'])}</b>",
                f'<a href="https://t.me/{alamat}/{nomor}">Lihat balasan</a>')
    return True


async def _tanyakan(chat, uid, t, peringatan=None):
    baris = [f"⚠️ <b>{peringatan}</b>"] if peringatan else []
    tanya = await chat.send_message(
        kartu("↩️ TULIS BALASAN", *baris, f"Tujuan: <b>{esc(t['judul'])}</b>",
              f"{PENANDA}.", "Dapat berupa teks, foto, video, dokumen, suara, atau stiker."),
        reply_markup=ForceReply(selective=True, input_field_placeholder="Tulis balasan…"))
    menunggu[f"{chat.id}:{tanya.message_id}"] = {"uid": uid, **t}
    simpan_menunggu()


@owner
async def balas_tautan(update, ctx):
    """/balas, tautan yang ditempel langsung, atau isian dari tombol menu."""
    msg = update.effective_message
    if update.effective_chat.type != "private":
        return await balas(update, "ℹ️ INFORMASI",
                           "Fitur balas lewat tautan hanya digunakan di chat pribadi dengan bot.")
    asli = getattr(msg, "_asli", msg)  # pesan yang benar-benar diketik owner
    sumber = asli.text or asli.caption or ""
    cocok = RE_TAUTAN.match(sumber)
    if not cocok:
        return await bantuan(update, "balas")
    try:
        tujuan = await cari_tujuan(ctx.bot, cocok)
    except (Ditolak, TelegramError) as e:
        tandai_gagal(msg)
        return await balas(update, "❌ TUJUAN TIDAK DAPAT DIPAKAI",
                           str(e) if isinstance(e, Ditolak) else alasan(e))
    sisa = sumber[cocok.end():].strip()
    media = asli.text is None
    if sisa or media:
        await _kirim_dan_lapor(update, ctx, tujuan, asli, cocok.end())
    elif msg.reply_to_message and not getattr(msg, "dari_isian", False):
        await _kirim_dan_lapor(update, ctx, tujuan, msg.reply_to_message)
    else:
        await _tanyakan(update.effective_chat, update.effective_user.id, tujuan)


async def pesan_tautan(update, ctx):
    """Pintu masuk tautan yang ditempel tanpa perintah."""
    user, msg = update.effective_user, update.effective_message
    if not user or user.id not in OWNERS:
        return
    if msg.text is None:  # tanpa teks, pemeriksa perintah ganda akan menganggap semua media sama
        update = SimpleNamespace(effective_message=Pesan(msg, dari_isian=False), effective_user=user,
                                 effective_chat=update.effective_chat, callback_query=None)
    await balas_tautan(update, ctx)


async def terima_balasan(update, ctx):
    """Proses isi balasan yang dikirim sebagai balasan atas pertanyaan bot."""
    msg, user, chat = update.message, update.effective_user, update.effective_chat
    if not msg or not msg.reply_to_message or not user or user.id not in OWNERS \
            or chat.type != "private":
        return
    tanya = msg.reply_to_message
    kunci = f"{chat.id}:{tanya.message_id}"
    if kunci not in menunggu:
        pengirim = tanya.from_user
        if pengirim and pengirim.id == ctx.bot.id and PENANDA in (tanya.text or ""):
            await msg.reply_text(kartu("ℹ️ PERMINTAAN SUDAH BERAKHIR",
                                       "Silakan salin dan kirim tautan pesannya kembali."))
        return
    if menunggu[kunci]["uid"] != user.id:
        return
    t = menunggu.pop(kunci)  # dikeluarkan dulu agar tidak terkirim dua kali
    if await _kirim_dan_lapor(update, ctx, t, msg):
        simpan_menunggu()
    else:
        await _tanyakan(chat, user.id, t, "Belum berhasil. Silakan coba lagi.")
