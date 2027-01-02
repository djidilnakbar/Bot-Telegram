"""Fitur lanjutan channel: tombol tautan, tanda tangan, jadwal posting, edit, polling, info."""
import html
import re
import time
from datetime import datetime, timedelta

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import BadRequest, TelegramError

from app.config import TZ, log
from app.handlers.channel import _channel_aktif, data, judul, pribadi, simpan_data
from app.utils import balas, bantuan, esc, isi_perintah, kartu, nama, tandai_gagal, zona

MAKS_ANTRIAN = 50
BATAS_TELAT = 3600  # detik; jadwal yang terlewat lebih lama tidak dikirim
RE_TOMBOL = re.compile(r"^\s*tombol\s*:\s*(.{1,60}?)\s+-\s+(https?://\S+)\s*$", re.I | re.M)
RE_WAKTU = re.compile(r"\s*(?:(\d{1,2})/(\d{1,2})\s+)?(\d{1,2})[:.](\d{2})"
                      rf"(?:\s*{datetime.now(TZ).tzname()}\b)?(?:\s+|$)", re.I)
BERKETERANGAN = ("photo", "video", "document", "audio", "animation", "voice")

data.setdefault("tanda", {})    # id channel -> tanda tangan
data.setdefault("antrian", [])  # posting terjadwal


def susun(cid, isi):
    """Pisahkan baris tombol, lalu tambahkan tanda tangan channel. isi berformat HTML."""
    tombol = [[Btn(html.unescape(t), url=html.unescape(u))] for t, u in RE_TOMBOL.findall(isi)]
    teks = RE_TOMBOL.sub("", isi).strip()
    tanda = data["tanda"].get(str(cid))
    if tanda:
        teks = f"{teks}\n\n{esc(tanda)}".strip()
    return teks, InlineKeyboardMarkup(tombol) if tombol else None


def muatan(msg, teks):
    """Isi posting dari pesan yang dibalas atau dari teks perintah (dapat disimpan ke JSON)."""
    r = msg.reply_to_message
    if not r:
        return {"isi": esc(teks)}
    if r.text:
        return {"isi": r.text_html}
    media = any(getattr(r, jenis, None) for jenis in BERKETERANGAN)
    return {"asal": [msg.chat_id, r.message_id], "isi": r.caption_html if media and r.caption else "",
            "media": media}


async def kirim(bot, cid, m):
    """Kirim satu posting ke channel dan kembalikan ID pesannya."""
    teks, tombol = susun(cid, m["isi"])
    if "asal" not in m:
        return (await bot.send_message(cid, teks, reply_markup=tombol)).message_id
    ubah = {"caption": teks} if m["media"] and teks else {}
    return (await bot.copy_message(cid, *m["asal"], reply_markup=tombol, **ubah)).message_id


@pribadi
async def tandatangan(update, ctx):
    teks = isi_perintah(update.effective_message).strip()
    if not teks or len(teks) > 200:
        return await bantuan(update, "tandatangan")
    cid = await _channel_aktif(update)
    if not cid:
        return
    if teks.lower() == "off":
        data["tanda"].pop(str(cid), None)
        hasil = "Tanda tangan dinonaktifkan."
    else:
        data["tanda"][str(cid)] = teks
        hasil = f"Setiap posting baru akan diakhiri dengan:\n<blockquote>{esc(teks)}</blockquote>"
    simpan_data()
    await balas(update, "✍️ TANDA TANGAN", f"Channel: <b>{judul(cid)}</b>", hasil)


def waktu_kirim(cocok, sekarang):
    hari, bulan, jam, menit = cocok.groups()
    t = sekarang.replace(hour=int(jam), minute=int(menit), second=0, microsecond=0)
    if hari:
        t = t.replace(month=int(bulan), day=int(hari))
        return t.replace(year=t.year + 1) if t <= sekarang else t
    return t + timedelta(days=1) if t <= sekarang else t


@pribadi
async def jadwalpost(update, ctx):
    msg = update.effective_message
    teks = isi_perintah(msg)
    cocok = RE_WAKTU.match(teks)
    try:
        t = waktu_kirim(cocok, datetime.now(TZ)) if cocok else None
    except ValueError:
        t = None
    sisa = teks[cocok.end():].strip() if cocok else ""
    if not t or not (sisa or msg.reply_to_message):
        return await bantuan(update, "jadwalpost")
    cid = await _channel_aktif(update)
    if not cid:
        return
    if len(data["antrian"]) >= MAKS_ANTRIAN:
        tandai_gagal(msg)
        return await balas(update, "ℹ️ ANTRIAN PENUH", f"Maksimal {MAKS_ANTRIAN} posting terjadwal.")
    nomor = max((a["no"] for a in data["antrian"]), default=0) + 1
    data["antrian"].append({"no": nomor, "cid": cid, "uid": update.effective_user.id,
                            "waktu": t.timestamp(), **muatan(msg, sisa)})
    simpan_data()
    await balas(update, "🗓 POSTING DIJADWALKAN",
                f"Nomor: <b>{nomor}</b>\nChannel: <b>{judul(cid)}</b>\n"
                f"Waktu: <b>{t:%d/%m/%Y %H:%M} {zona()}</b>",
                f"Batalkan dengan <code>/batalpost {nomor}</code>.",
                "<i>Bila membalas pesan, jangan hapus pesan asalnya sebelum terkirim.</i>")


@pribadi
async def antrian(update, ctx):
    if not data["antrian"]:
        return await balas(update, "🗓 ANTRIAN POSTING", "Belum ada posting terjadwal.")
    baris = []
    for a in sorted(data["antrian"], key=lambda a: a["waktu"]):
        cuplik = html.unescape(re.sub(r"<[^>]+>", "", a["isi"]))[:40] or "(media)"
        baris.append(f"<b>{a['no']}.</b> {datetime.fromtimestamp(a['waktu'], TZ):%d/%m %H:%M} {zona()} "
                     f"• {judul(a['cid'])}\n{esc(cuplik)}")
    for n in range(0, len(baris), 15):  # batas panjang pesan Telegram
        await balas(update, "🗓 ANTRIAN POSTING", *baris[n:n + 15])


@pribadi
async def batalpost(update, ctx):
    if not ctx.args or not ctx.args[0].isdecimal():
        return await bantuan(update, "batalpost")
    nomor = int(ctx.args[0])
    sisa = [a for a in data["antrian"] if a["no"] != nomor]
    ada = len(sisa) < len(data["antrian"])
    data["antrian"] = sisa
    simpan_data()
    if not ada:
        tandai_gagal(update.effective_message)
    await balas(update, "🗓 ANTRIAN POSTING",
                f"Jadwal nomor {nomor} dibatalkan." if ada else "Nomor jadwal tidak ditemukan.")


async def cek_antrian(ctx):
    sekarang = time.time()
    for a in [a for a in data["antrian"] if a["waktu"] <= sekarang]:
        if a not in data["antrian"]:
            continue
        data["antrian"].remove(a)  # dikeluarkan dulu agar tidak terkirim dua kali
        simpan_data()
        try:
            if str(a["cid"]) not in data["channel"]:
                hasil = "Dibatalkan: channel sudah dilepas."
            elif sekarang - a["waktu"] > BATAS_TELAT:
                hasil = "Tidak dikirim: bot tidak aktif saat jadwalnya. Silakan jadwalkan ulang."
            else:
                await kirim(ctx.bot, a["cid"], a)
                hasil = f"Terkirim ke <b>{judul(a['cid'])}</b>."
        except TelegramError as e:
            log.warning("Jadwal posting %s gagal: %s", a["no"], e.message)
            hasil = f"Gagal: {esc(e.message)}"
        try:
            await ctx.bot.send_message(a["uid"], kartu(f"🗓 JADWAL NOMOR {a['no']}", hasil))
        except TelegramError as e:
            log.warning("Laporan jadwal gagal: %s", e.message)


@pribadi
async def editpost(update, ctx):
    bagian = isi_perintah(update.effective_message).split(maxsplit=1)
    cocok = re.fullmatch(r"(?:(?:https?://)?t\.me/(?:c/(\d+)|(\w+))/(?:\d+/)?)?(\d+)", bagian[0]) if bagian else None
    if not cocok or len(bagian) < 2:
        return await bantuan(update, "editpost")
    cid = await _channel_aktif(update)
    if not cid:
        return
    privat, publik, nomor = cocok.groups()
    if (privat and str(cid) != f"-100{privat}") or (
            publik and ((await ctx.bot.get_chat(cid)).username or "").lower() != publik.lower()):
        tandai_gagal(update.effective_message)
        return await balas(update, "ℹ️ INFORMASI", "Tautan tersebut bukan dari channel aktif.")
    teks, tombol = susun(cid, esc(bagian[1]))
    try:
        await ctx.bot.edit_message_text(teks, chat_id=cid, message_id=int(nomor), reply_markup=tombol)
    except BadRequest as e:
        if "no text" not in e.message.lower():
            raise
        await ctx.bot.edit_message_caption(chat_id=cid, message_id=int(nomor),
                                           caption=teks, reply_markup=tombol)
    await balas(update, "✏️ POSTING DIPERBARUI", f"Posting <b>{nomor}</b> di <b>{judul(cid)}</b> telah diubah.")


@pribadi
async def polling(update, ctx):
    tanya, *opsi = [x.strip() for x in isi_perintah(update.effective_message).split("|")]
    opsi = [o for o in opsi if o]
    if not tanya or not 2 <= len(opsi) <= 10 or len(tanya) > 300 or max(map(len, opsi)) > 100:
        return await bantuan(update, "polling")
    cid = await _channel_aktif(update)
    if not cid:
        return
    await ctx.bot.send_poll(cid, tanya, opsi)
    await balas(update, "📊 POLLING TERKIRIM", f"Polling telah tayang di <b>{judul(cid)}</b>.")


@pribadi
async def infochannel(update, ctx):
    cid = await _channel_aktif(update)
    if not cid:
        return
    chat = await ctx.bot.get_chat(cid)
    jumlah = await ctx.bot.get_chat_member_count(cid)
    antre = sum(a["cid"] == cid for a in data["antrian"])
    await balas(update, "📈 INFORMASI CHANNEL",
                f"🏷 <b>{esc(chat.title)}</b>\n"
                f"🔗 {'@' + esc(chat.username) if chat.username else 'Channel privat'}\n"
                f"👥 Pelanggan: <b>{jumlah}</b>\n🗓 Posting terjadwal: <b>{antre}</b>\n"
                f"✍️ Tanda tangan: <b>{esc(data['tanda'].get(str(cid), 'nonaktif'))}</b>")


# ── Sapaan pelanggan baru ─────────────────────────────────────────────
JEDA_SAPA = 10   # detik; yang bergabung berdekatan disapa dalam satu pesan
MAKS_NAMA = 20

data.setdefault("sapa_mati", [])   # id channel yang sapaannya dimatikan
data.setdefault("sapa_akhir", {})  # id channel -> id pesan sapaan terakhir
menunggu = {}                      # id channel -> {id user: tautan nama}


async def sapa_masuk(ctx, chat, user):
    """Dipanggil saat pelanggan baru bergabung ke channel."""
    cid = str(chat.id)
    if cid not in data["channel"] or cid in data["sapa_mati"]:
        return
    antre = menunggu.setdefault(chat.id, {})
    if not antre:
        ctx.job_queue.run_once(kirim_sapaan, JEDA_SAPA, data=chat.id)
    antre[user.id] = nama(user)


async def kirim_sapaan(ctx):
    cid = ctx.job.data
    orang = list(menunggu.pop(cid, {}).values())
    if not orang or str(cid) in data["sapa_mati"] or str(cid) not in data["channel"]:
        return
    daftar = ", ".join(orang[:MAKS_NAMA])
    if len(orang) > MAKS_NAMA:
        daftar += f", dan {len(orang) - MAKS_NAMA} lainnya"
    baris = [f"Yth. {daftar},\nselamat datang di <b>{judul(cid)}</b>.",
             "Terima kasih telah bergabung. Semoga informasi yang kami sajikan bermanfaat bagi Anda."]
    try:
        baris.append(f"👥 Total pelanggan: <b>{await ctx.bot.get_chat_member_count(cid)}</b>")
    except TelegramError:
        pass
    try:  # senyap, agar pelanggan lain tidak menerima bunyi notifikasi
        pesan = await ctx.bot.send_message(cid, kartu("👋 SELAMAT DATANG", *baris),
                                           disable_notification=True)
    except TelegramError as e:
        log.warning("Sapaan channel %s gagal: %s", cid, e.message)
        return
    lama = data["sapa_akhir"].get(str(cid))
    data["sapa_akhir"][str(cid)] = pesan.message_id
    simpan_data()
    if lama:  # hanya sapaan terbaru yang disimpan agar channel tetap rapi
        try:
            await ctx.bot.delete_message(cid, lama)
        except TelegramError:
            pass


@pribadi
async def sambutchannel(update, ctx):
    pilihan = ctx.args[0].lower() if ctx.args else ""
    if pilihan not in ("on", "off"):
        return await bantuan(update, "sambutchannel")
    cid = await _channel_aktif(update)
    if not cid:
        return
    mati = [c for c in data["sapa_mati"] if c != str(cid)]
    data["sapa_mati"] = mati + ([str(cid)] if pilihan == "off" else [])
    simpan_data()
    await balas(update, "👋 SAPAAN CHANNEL",
                f"Sapaan pelanggan baru di <b>{judul(cid)}</b> kini "
                f"{'diaktifkan' if pilihan == 'on' else 'dinonaktifkan'}.")
