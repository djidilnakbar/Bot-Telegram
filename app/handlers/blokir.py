"""Blokir otomatis anggota grup atau pelanggan channel yang keluar sendiri."""
import asyncio
import json
import time
from datetime import datetime

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import BadRequest, RetryAfter, TelegramError

from app import jarak
from app.config import OWNERS, ROOT, TZ, log
from app.handlers import channel as kanal
from app.utils import bantuan, balas, esc, kartu, nama, owner, tandai_gagal, zona

BERKAS = ROOT / "blokir.json"
PER_HALAMAN = 8
UMUR_NOTIF = 10   # detik; notifikasi di grup/channel dihapus otomatis
UMUR_PANEL = 120  # detik; panel yang dibuka di dalam channel
try:
    data = json.loads(BERKAS.read_text("utf-8"))
except FileNotFoundError:
    data = {}  # berkas rusak sengaja tidak diabaikan, agar daftar blokir tidak tertimpa


def simpan():
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(BERKAS)


def catatan(cid):
    return data.setdefault(str(cid), {"aktif": False, "judul": str(cid), "daftar": {}})


def aktif(cid):
    return data.get(str(cid), {}).get("aktif", False)


def _titik(v):
    return "🟢 Aktif" if v else "🔴 Nonaktif"


async def atur(bot, cid, nyala):
    """Nyalakan atau matikan. Kembalikan pesan penolakan, atau None bila berhasil."""
    chat = await bot.get_chat(cid)
    if nyala:
        if chat.type == "group":
            return ("Blokir hanya berlaku di supergroup. Ubah grup menjadi supergroup "
                    "(misalnya aktifkan riwayat chat untuk anggota baru), lalu coba lagi.")
        saya = await bot.get_chat_member(cid, bot.id)
        if saya.status != "administrator" or not saya.can_restrict_members:
            return "Jadikan bot admin dengan izin memblokir anggota, lalu coba lagi."
    c = catatan(cid)
    c["aktif"], c["judul"] = nyala, chat.title
    simpan()
    return None


# ── Notifikasi di grup / channel ─────────────────────────────────────
async def _hapus_pesan(ctx):
    cid, nomor = ctx.job.data
    try:
        await ctx.bot.delete_message(cid, nomor)
    except TelegramError:
        pass  # sudah dihapus lebih dulu


def _hapus_nanti(ctx, cid, nomor, detik):
    ctx.job_queue.run_once(_hapus_pesan, detik, data=(cid, nomor))


async def _notifikasi(ctx, chat, user):
    tempat, peran = ("channel", "pelanggan") if chat.type == "channel" else ("grup", "anggota")
    identitas = [f"👤 Nama: {nama(user)}"]
    if user.username:
        identitas.append(f"🔖 Username: @{esc(user.username)}")
    identitas += [f"🕒 Waktu: {datetime.now(TZ):%d/%m/%Y, %H:%M} {zona()}",
                  "⛔ Status: <b>Akses diblokir</b>"]
    teks = kartu(
        f"🛡 NOTIFIKASI KEAMANAN | @{ctx.bot.username}",
        f"Sistem mendeteksi seorang {peran} telah meninggalkan {tempat} "
        f"<b>{esc(chat.title)}</b>.",
        "\n".join(identitas),
        f"Demi menjaga keamanan dan ketertiban {tempat}, akun tersebut telah diblokir "
        "secara otomatis dan tidak dapat bergabung kembali tanpa persetujuan pengelola.",
        f"<i>Pesan ini akan terhapus otomatis dalam {UMUR_NOTIF} detik.</i>")
    try:
        pesan = await _ulangi(ctx.bot.send_message, chat.id, teks, disable_notification=True)
    except TelegramError as e:
        return log.warning("Notifikasi blokir di %s gagal: %s", chat.id, e.message)
    _hapus_nanti(ctx, chat.id, pesan.message_id, UMUR_NOTIF)


# ── Kejadian keluar ───────────────────────────────────────────────────
def _di_dalam(m):
    return m.status in ("member", "administrator", "creator") or (
        m.status == "restricted" and m.is_member)


async def _ulangi(fungsi, *args, **kwargs):
    """Satu kali coba ulang bila Telegram meminta jeda (banyak yang keluar sekaligus)."""
    try:
        return await fungsi(*args, **kwargs)
    except RetryAfter as e:
        jeda = getattr(e.retry_after, "total_seconds", lambda: e.retry_after)()
        await asyncio.sleep(jeda + 1)
        return await fungsi(*args, **kwargs)


async def _lapor(bot, teks, tombol=None):
    for uid in OWNERS:
        try:
            await bot.send_message(uid, teks, reply_markup=tombol, disable_notification=True)
        except TelegramError as e:  # owner belum pernah menekan /start
            log.warning("Laporan blokir ke %s gagal: %s", uid, e.message)


async def keluar(update, ctx):
    cm = update.chat_member
    chat, lama, baru = cm.chat, cm.old_chat_member, cm.new_chat_member
    user = baru.user
    c = data.get(str(chat.id))
    if not c:
        return
    # blokir dicabut (lewat /unban atau pengaturan Telegram): keluarkan dari daftar
    if lama.status == "kicked" and baru.status != "kicked":
        if c["daftar"].pop(str(user.id), None):
            simpan()
        return
    # hanya yang keluar sendiri; yang dikeluarkan admin tidak disentuh
    if not (c["aktif"] and _di_dalam(lama) and not _di_dalam(baru) and baru.status != "kicked"
            and cm.from_user.id == user.id):
        return
    if user.is_bot or user.id in OWNERS or lama.status in ("administrator", "creator"):
        return
    jenis = "Channel" if chat.type == "channel" else "Grup"
    identitas = (f"👤 {nama(user)}\n🆔 <code>{user.id}</code>\n"
                 f"🏷 {jenis}: <b>{esc(chat.title)}</b>")
    try:
        await _ulangi(chat.ban_member, user.id)
    except TelegramError as e:
        log.warning("Blokir otomatis %s di %s gagal: %s", user.id, chat.id, e.message)
        return await _lapor(ctx.bot, kartu("❌ BLOKIR OTOMATIS GAGAL", identitas, esc(e.message),
                                           "Periksa izin admin bot untuk memblokir anggota."))
    c["judul"] = chat.title
    c["daftar"][str(user.id)] = [user.full_name, int(time.time())]
    simpan()
    if c.get("notif", True):
        await _notifikasi(ctx, chat, user)
    waktu = f"🕒 {datetime.now(TZ):%d/%m/%Y %H:%M} {zona()}"
    await _lapor(ctx.bot, kartu("⛔ ANGGOTA KELUAR DIBLOKIR", identitas, waktu),
                 InlineKeyboardMarkup([[Btn("✅ Buka Blokir",
                                            callback_data=f"b:lapor:{chat.id}:{user.id}")]]))


# ── Tampilan ──────────────────────────────────────────────────────────
def jenis_chat(cid):
    return "Channel" if str(cid) in kanal.data["channel"] else "Grup"


def dikenal(cid):
    return str(cid) in kanal.data["channel"] or str(cid) in jarak.simpanan["grup"] or str(cid) in data


def judul_chat(cid):
    k = str(cid)
    return (kanal.data["channel"].get(k) or jarak.simpanan["grup"].get(k)
            or data.get(k, {}).get("judul") or k)


def pemilih():
    """Panel chat pribadi: grup dan channel bot ini dalam satu halaman."""
    titik = lambda v: "🟢" if v else "🔴"
    tombol, isi = [], []
    for ikon, jenis, cid in (("👥", "Grup", jarak.aktif()), ("📢", "Channel", kanal.aktif())):
        if not cid:
            isi.append(f"{ikon} <b>{jenis}</b>: belum terhubung")
            continue
        c = data.get(str(cid), {})
        nyala, notif = c.get("aktif", False), c.get("notif", True)
        isi.append(f"{ikon} <b>{esc(judul_chat(cid))}</b>\nBlokir otomatis: {_titik(nyala)}\n"
                   f"Notifikasi: {_titik(notif)}\nTotal terblokir: <b>{len(c.get('daftar', {}))}</b>")
        tombol.append([Btn(f"{titik(nyala)} {ikon} Blokir {jenis}", callback_data=f"b:set:{cid}:{int(not nyala)}"),
                       Btn(f"{titik(notif)} 🔔 Notifikasi", callback_data=f"b:notif:{cid}:{int(not notif)}")])
        tombol.append([Btn(f"📋 Terblokir {jenis}", callback_data=f"b:daftar:{cid}:0")])
    tombol.append([Btn("⬅️ Beranda", callback_data="m:beranda")])
    return kartu("🚪 BLOKIR SAAT KELUAR", *isi), InlineKeyboardMarkup(tombol)


def panel(cid, tempat):
    """tempat: jenis chat lokasi panel ditampilkan (private, supergroup, channel)."""
    jenis, c = jenis_chat(cid), data.get(str(cid), {})
    nyala, notif = c.get("aktif", False), c.get("notif", True)
    titik = lambda v: "🟢" if v else "🔴"
    tombol = [
        [Btn(f"{titik(nyala)} 🚪 Blokir", callback_data=f"b:set:{cid}:{int(not nyala)}"),
         Btn(f"{titik(notif)} 🔔 Notifikasi", callback_data=f"b:notif:{cid}:{int(not notif)}")],
        [Btn("📋 Daftar Terblokir", callback_data=f"b:daftar:{cid}:0")],
    ]
    if jenis == "Channel":
        sapa = str(cid) not in kanal.data.get("sapa_mati", [])
        tombol[1].append(Btn(f"{titik(sapa)} 👋 Sapaan", callback_data=f"b:sapa:{cid}:{int(not sapa)}"))
    tombol.append([Btn("✖️ Tutup", callback_data="b:tutup") if tempat == "channel" else
                   Btn("⬅️ Ganti Grup/Channel", callback_data="b:panel") if tempat == "private" else
                   Btn("⬅️ Beranda", callback_data="m:beranda")])
    return kartu(
        f"🚪 PERLINDUNGAN {jenis.upper()}", f"🏷 <b>{esc(judul_chat(cid))}</b>",
        f"Blokir otomatis: {_titik(nyala)}\nNotifikasi: {_titik(notif)}\n"
        f"Total terblokir: <b>{len(c.get('daftar', {}))}</b>",
        "<i>Yang keluar sendiri langsung diblokir. Admin, owner, dan bot dikecualikan.</i>"
    ), InlineKeyboardMarkup(tombol)


def halaman_daftar(cid, hal):
    """Selalu ditampilkan di chat pribadi, agar nama dan ID tidak terlihat anggota."""
    orang = sorted(data.get(str(cid), {}).get("daftar", {}).items(), key=lambda x: -x[1][1])
    akhir = max(0, (len(orang) - 1) // PER_HALAMAN)
    hal = min(max(hal, 0), akhir)
    bagian = orang[hal * PER_HALAMAN:(hal + 1) * PER_HALAMAN]
    baris = [f"🏷 <b>{esc(judul_chat(cid))}</b>"]
    baris += [f"▪️ {esc(n)}\n<code>{u}</code> • {datetime.fromtimestamp(t, TZ):%d/%m/%Y %H:%M} {zona()}"
              for u, (n, t) in bagian]
    baris.append(f"<i>Halaman {hal + 1}/{akhir + 1}. Tekan nama untuk membuka blokir.</i>"
                 if orang else "Belum ada yang diblokir otomatis.")
    tombol = [[Btn(f"✅ {n[:30]}", callback_data=f"b:buka:{cid}:{u}:{hal}")] for u, (n, _) in bagian]
    geser = []
    if hal:
        geser.append(Btn("◀️", callback_data=f"b:daftar:{cid}:{hal - 1}"))
    if hal < akhir:
        geser.append(Btn("▶️", callback_data=f"b:daftar:{cid}:{hal + 1}"))
    if geser:
        tombol.append(geser)
    tombol.append([Btn("⬅️ Kembali", callback_data=f"b:lihat:{cid}")])
    return kartu("📋 DAFTAR TERBLOKIR", *baris), InlineKeyboardMarkup(tombol)


async def _tampil(q, teks, tombol):
    try:
        await q.edit_message_text(teks, reply_markup=tombol)
    except BadRequest as e:
        if "not modified" not in e.message.lower():
            raise


async def klik_blokir(update, ctx):
    q, chat = update.callback_query, update.effective_chat
    uid = q.from_user.id
    if uid not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    aksi, *arg = q.data.split(":")[1:]
    pribadi = chat.type == "private"
    try:
        if aksi == "tutup":
            await q.answer()
            return await q.message.delete()
        if aksi == "panel":
            await q.answer()
            return await _tampil(q, *(pemilih() if pribadi else panel(chat.id, chat.type)))
        cid = int(arg[0])
        # di grup/channel, tombol hanya boleh mengatur tempat itu sendiri
        if not pribadi and cid != chat.id:
            return await q.answer("Atur lewat chat pribadi dengan bot.", show_alert=True)
        if not dikenal(cid):
            return await q.answer("Tidak ditemukan. Buka menu kembali.", show_alert=True)
        if aksi == "set":
            tolak = await atur(ctx.bot, cid, arg[1] == "1")
            if tolak:
                return await q.answer(tolak[:200], show_alert=True)
            await q.answer(f"{_titik(arg[1] == '1')}: Blokir otomatis")
        elif aksi == "notif":
            c = catatan(cid)
            c["notif"], c["judul"] = arg[1] == "1", judul_chat(cid)
            simpan()
            await q.answer(f"{_titik(c['notif'])}: Notifikasi")
        elif aksi == "sapa":
            mati = [x for x in kanal.data.get("sapa_mati", []) if x != str(cid)]
            kanal.data["sapa_mati"] = mati + ([str(cid)] if arg[1] == "0" else [])
            kanal.simpan_data()
            await q.answer(f"{_titik(arg[1] == '1')}: Sapaan pelanggan")
        elif aksi == "lihat":
            await q.answer()
        elif aksi == "daftar":
            if pribadi:
                await q.answer()
                return await _tampil(q, *halaman_daftar(cid, int(arg[1])))
            teks, tombol = halaman_daftar(cid, 0)
            try:
                await ctx.bot.send_message(uid, teks, reply_markup=tombol)
            except TelegramError:
                return await q.answer("Kirim /start ke bot di chat pribadi, lalu coba lagi.",
                                      show_alert=True)
            return await q.answer("📋 Daftar dikirim ke chat pribadi Anda.", show_alert=True)
        elif aksi in ("buka", "lapor"):
            target = arg[1]
            await ctx.bot.unban_chat_member(cid, int(target), only_if_banned=True)
            if data.get(str(cid), {}).get("daftar", {}).pop(target, None):
                simpan()
            await q.answer("✅ Blokir dicabut. Ia dapat bergabung kembali.", show_alert=True)
            if aksi == "lapor":
                return await q.edit_message_reply_markup(None)
            return await _tampil(q, *halaman_daftar(cid, int(arg[2])))
        else:
            return await q.answer()
        await _tampil(q, *(pemilih() if pribadi else panel(cid, chat.type)))
    except TelegramError as e:
        log.warning("Tombol blokir gagal: %s", e.message)
        try:
            await q.answer(f"❌ Gagal: {e.message}"[:200], show_alert=True)
        except TelegramError:
            pass


async def menu_channel(update, ctx):
    """/menu yang dikirim di dalam channel. Hanya admin bisa posting; tombol hanya untuk owner."""
    pesan = update.channel_post
    chat = pesan.chat
    tag = pesan.text.split()[0].partition("@")[2]
    if str(chat.id) not in kanal.data["channel"] or (tag and tag.lower() != ctx.bot.username.lower()):
        return
    teks, tombol = panel(chat.id, "channel")
    try:
        kirim = await ctx.bot.send_message(chat.id, teks, reply_markup=tombol,
                                           disable_notification=True)
        _hapus_nanti(ctx, chat.id, kirim.message_id, UMUR_PANEL)
        await pesan.delete()  # perintah tidak perlu tertinggal di channel
    except TelegramError as e:
        log.warning("Menu channel %s gagal: %s", chat.id, e.message)


# ── Perintah ketik ────────────────────────────────────────────────────
async def _saklar(update, ctx, cmd, cid):
    if not ctx.args or ctx.args[0].lower() not in ("on", "off"):
        return await bantuan(update, cmd)
    nyala = ctx.args[0].lower() == "on"
    tolak = await atur(ctx.bot, cid, nyala)
    if tolak:
        tandai_gagal(update.effective_message)
        return await balas(update, "❌ BELUM DAPAT DIAKTIFKAN", tolak)
    await balas(update, "✅ PENGATURAN DIPERBARUI",
                f"<b>{esc(catatan(cid)['judul'])}</b>\nBlokir saat keluar: {_titik(nyala)}")


@owner(hanya_grup=True)
async def blokirkeluar(update, ctx):
    await _saklar(update, ctx, "blokirkeluar", update.effective_chat.id)


@kanal.pribadi
async def blokirchannel(update, ctx):
    cid = await kanal._channel_aktif(update)
    if cid:
        await _saklar(update, ctx, "blokirchannel", cid)


@owner
async def terblokir(update, ctx):
    chat = update.effective_chat
    teks, tombol = pemilih() if chat.type == "private" else panel(chat.id, chat.type)
    await update.effective_chat.send_message(teks, reply_markup=tombol)
