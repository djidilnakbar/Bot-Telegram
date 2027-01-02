"""Daget (DANA Kaget): dibuat dan dikelola owner sepenuhnya dari chat pribadi.

Bot tidak membuat atau memegang saldo. Link DANA Kaget dibuat di aplikasi DANA,
lalu bot membagikannya ke grup/saluran sebagai kartu bertombol klaim.
"""
import json
import re
import time
from datetime import datetime
from urllib.parse import urlsplit

from telegram import ForceReply, InlineKeyboardButton as Btn, InlineKeyboardMarkup, LinkPreviewOptions
from telegram.error import BadRequest, TelegramError
from telegram.ext import filters

from app import jarak
from app.config import OWNERS, ROOT, TZ, log
from app.handlers import channel as kanal
from app.handlers.balas import alasan as alasan_telegram
from app.handlers.channel_pro import BATAS_TELAT, RE_WAKTU, waktu_kirim
from app.utils import balas, esc, isi_perintah, kartu, owner, zona

BERKAS = ROOT / "daget.json"
MASA_AKTIF = 24 * 3600  # link DANA Kaget berlaku paling lama 24 jam
MAKS_PESAN = 500
MAKS_RIWAYAT = 30
MAKS_TANYA = 50

# pesan yang hanya berisi/diawali link DANA, ditempel tanpa perintah
SARING_DANA = (filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE & filters.TEXT
               & ~filters.COMMAND & ~filters.REPLY & ~filters.FORWARDED
               & filters.Regex(re.compile(r"^\s*https://link\.dana\.id/", re.I)))
SARING_JAWAB = (filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE & filters.TEXT
                & filters.REPLY & ~filters.COMMAND)
JENIS = {"grup": ("👥", "Grup"), "saluran": ("📢", "Saluran"),
         "keduanya": ("🎯", "Grup + Saluran")}
PENANDA = "Jawab dengan membalas pesan ini"
TANPA_PRATINJAU = LinkPreviewOptions(is_disabled=True)
STATUS = {"draf": "📝 Draf", "jadwal": "⏰ Terjadwal", "mengirim": "📤 Mengirim",
          "tayang": "🟢 Tayang", "selesai": "🏁 Selesai"}

try:
    data = json.loads(BERKAS.read_text("utf-8"))
except FileNotFoundError:
    data = {}  # berkas rusak sengaja tidak diabaikan, agar riwayat tidak tertimpa
data.setdefault("nomor", 0)
data.setdefault("daget", {})  # nomor -> rincian
data.setdefault("tanya", {})  # "chat:pesan" -> [uid, jenis, nomor]


def simpan():
    lama = [k for k, d in data["daget"].items() if d["status"] == "selesai"]
    for k in lama[:-MAKS_RIWAYAT]:
        del data["daget"][k]
    for k in list(data["tanya"])[:-MAKS_TANYA]:
        del data["tanya"][k]
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(BERKAS)


# ── Data ──────────────────────────────────────────────────────────────
def periksa_link(teks):
    """Hanya link DANA Kaget resmi. Mengembalikan link, atau None."""
    try:
        u = urlsplit(teks)
    except ValueError:
        return None
    sah = (u.scheme == "https" and u.netloc.lower() == "link.dana.id"
           and "kaget" in u.path.lower() and u.query and len(teks) <= 1000)
    return teks if sah else None


def samarkan(link):
    """Link tidak ditampilkan utuh, agar tangkapan layar tidak bisa dipakai klaim."""
    return f"link.dana.id{urlsplit(link).path}?••••{link[-4:]}"


def per_jenis():
    """Tujuan terdaftar, dipisah: grup dan saluran."""
    return {"grup": list(jarak.simpanan["grup"]), "saluran": list(kanal.data["channel"])}


def bagian(jenis):
    """Kelompok tujuan yang dicakup satu jenis daget."""
    return ["grup", "saluran"] if jenis == "keduanya" else [jenis]


def boleh(jenis):
    return [c for k in bagian(jenis) for c in per_jenis()[k]]


def tombol_daftarkan(kelompok):
    return Btn(f"🔗 Daftarkan {kelompok.title()}",
               callback_data="x:tambahgrup" if kelompok == "grup" else "x:tambahchannel")


def belum_lengkap(d):
    """Daget Grup + Saluran wajib memiliki tujuan dari kedua kelompok."""
    return any(not set(d["tujuan"]) & set(per_jenis()[k]) for k in bagian(d["jenis"]))


def pilihan_tujuan(no, d):
    """Tombol tujuan untuk draf, sesuai jenisnya."""
    nama, tombol = daftar_tujuan(), []
    for kelompok in bagian(d["jenis"]):
        ids = per_jenis()[kelompok]
        if not ids:
            tombol.append([tombol_daftarkan(kelompok)])
            continue
        tombol += [[Btn(("✅ " if c in d["tujuan"] else "⬜ ") + nama[c], callback_data=f"d:tujuan:{no}:{c}")]
                   for c in ids]
        if len(ids) > 1:
            kata = "Lepas" if all(c in d["tujuan"] for c in ids) else "Pilih"
            tombol.append([Btn(f"☑️ {kata} Semua {kelompok.title()}",
                               callback_data=f"d:semua:{no}:{kelompok}")])
    return tombol


def daftar_tujuan():
    hasil = {c: f"👥 {jarak.label(c)}" for c in jarak.simpanan["grup"]}
    hasil.update({c: f"📢 {t}" for c, t in kanal.data["channel"].items()})
    return hasil


def jam(t):
    return f"{datetime.fromtimestamp(t, TZ):%d/%m/%Y %H:%M} {zona()}"


def kembar(link, jenis, kecuali=None):
    """Nomor daget aktif dengan link yang sama di jenis yang sama, bila ada."""
    for no, d in data["daget"].items():
        if (no != kecuali and d["link"] == link and d["status"] != "selesai"
                and (jenis in (None, "keduanya") or d.get("jenis") in (None, "keduanya", jenis))):
            return no


def buat(uid, isi, jenis=None):
    """Buat draf dari 'link [pesan]'. Mengembalikan (nomor, None) atau (None, alasan)."""
    bagian = isi.split(maxsplit=1)
    link = periksa_link(bagian[0]) if bagian else None
    if not link:
        return None, ("Gunakan link DANA Kaget resmi, yang diawali "
                      "<code>https://link.dana.id/</code> dan berasal dari menu DANA Kaget.")
    pesan = bagian[1].strip() if len(bagian) > 1 else ""
    if len(pesan) > MAKS_PESAN:
        return None, f"Pesan pengantar maksimal {MAKS_PESAN} karakter."
    ada = kembar(link, jenis)
    if ada:
        return None, f"Link ini sudah terdaftar sebagai Daget #{ada}."
    data["nomor"] += 1
    no = str(data["nomor"])
    data["daget"][no] = {"uid": uid, "link": link, "pesan": pesan, "dibuat": time.time(),
                         "status": "draf", "jenis": jenis, "tujuan": [], "pin": True, "waktu": None, "terkirim": []}
    simpan()
    return no, None


# ── Tampilan di chat pribadi ──────────────────────────────────────────
def _hitung(jenis):
    return {s: sum(d["status"] == s and d.get("jenis") == jenis for d in data["daget"].values())
            for s in STATUS}


def panel():
    from app.handlers import daget_hapus  # diimpor di sini agar tidak saling mengimpor
    baris = []
    for jenis, (ikon, judul) in JENIS.items():
        n = _hitung(jenis)
        baris.append(f"{ikon} <b>{judul}</b>\n🟢 Tayang: {n['tayang']} • ⏰ Terjadwal: {n['jadwal']} • 📝 Draf: {n['draf']}")
    return kartu(
        "🎁 PUSAT DAGET", "Pilih tempat pembagian DANA Kaget.", *baris,
        "<i>Anda juga dapat langsung menempel link DANA Kaget di sini.</i>"
    ), InlineKeyboardMarkup([
        [Btn("👥 Daget Grup", callback_data="d:menu:grup")],
        [Btn("📢 Daget Saluran", callback_data="d:menu:saluran")],
        [Btn("🎯 Daget Grup + Saluran", callback_data="d:menu:keduanya")],
        *([[Btn("🧹 Bersihkan Daftar Daget", callback_data="dm:pilih:semua")]]
          if daget_hapus.bisa_dihapus("semua") else []),
        [Btn("⬅️ Beranda", callback_data="m:beranda")]])


def panel_jenis(jenis):
    ikon, judul = JENIS[jenis]
    n = _hitung(jenis)
    terdaftar = "\n".join(f"Terdaftar {k}: <b>{len(per_jenis()[k])}</b>" for k in bagian(jenis))
    uraian = ("Satu DANA Kaget untuk grup dan saluran sekaligus." if jenis == "keduanya"
              else f"Kelola DANA Kaget khusus {judul.lower()}.")
    return kartu(
        f"{ikon} DAGET {judul.upper()}",
        uraian,
        f"{terdaftar}\n🟢 Tayang: <b>{n['tayang']}</b>\n"
        f"⏰ Terjadwal: <b>{n['jadwal']}</b>\n📝 Draf: <b>{n['draf']}</b>"
    ), InlineKeyboardMarkup([
        [Btn(f"➕ Buat Daget {judul}", callback_data=f"d:baru:{jenis}")],
        [Btn(f"📋 Daftar Daget {judul}", callback_data=f"d:daftar:{jenis}")],
        [tombol_daftarkan(k) for k in bagian(jenis)],
        [Btn("⬅️ Kembali", callback_data="d:panel")]])


def halaman_daftar(jenis):
    from app.handlers import daget_hapus
    ikon, judul = JENIS[jenis]
    urut = sorted((x for x in data["daget"].items() if x[1].get("jenis") == jenis),
                  key=lambda x: -int(x[0]))[:15]
    tombol = [[Btn(f"{STATUS[d['status']]} • #{no} • {datetime.fromtimestamp(d['dibuat'], TZ):%d/%m %H:%M} {zona()}",
                   callback_data=f"d:lihat:{no}")] for no, d in urut]
    tombol += daget_hapus.tombol_hapus(jenis)
    tombol.append([Btn("⬅️ Kembali", callback_data=f"d:menu:{jenis}")])
    return kartu(f"{ikon} DAFTAR DAGET {judul.upper()}", "Pilih daget untuk melihat rinciannya." if urut
                 else "Belum ada daget."), InlineKeyboardMarkup(tombol)


def rincian(no):
    d = data["daget"][no]
    nama = daftar_tujuan()
    baris = [f"Status: <b>{STATUS[d['status']]}</b>\n🔗 <code>{esc(samarkan(d['link']))}</code>",
             f"<blockquote>{esc(d['pesan'])}</blockquote>" if d["pesan"] else "<i>Tanpa pesan pengantar.</i>"]
    tombol, jenis = [], d.get("jenis")
    if d["status"] == "draf" and not jenis:
        baris.append("📍 <b>Daget ini untuk grup, saluran, atau keduanya?</b>")
        tombol = [[Btn("👥 Untuk Grup", callback_data=f"d:jenis:{no}:grup")],
                  [Btn("📢 Untuk Saluran", callback_data=f"d:jenis:{no}:saluran")],
                  [Btn("🎯 Untuk Keduanya", callback_data=f"d:jenis:{no}:keduanya")],
                  [Btn("🗑 Hapus Draf", callback_data=f"d:buang:{no}")]]
    elif d["status"] == "draf":
        tombol = pilihan_tujuan(no, d)
        rinci = "\n".join(f"{JENIS[k][0]} {JENIS[k][1]}: <b>{len(set(d['tujuan']) & set(per_jenis()[k]))}</b>"
                          f" dari <b>{len(per_jenis()[k])}</b>" for k in bagian(jenis))
        baris.append(f"📍 <b>Tujuan terpilih</b>\n{rinci}")
        syarat = ("Pilih minimal satu grup <b>dan</b> satu saluran" if jenis == "keduanya"
                  else f"Pilih {jenis}")
        baris.append(f"{syarat}, lalu tekan <b>Kirim</b>.\n"
                     "<i>Bot harus menjadi admin di tujuan. Baru mendaftarkan? Tekan Muat Ulang.</i>")
        tombol += [
            [Btn(f"{'🟢' if d['pin'] else '🔴'} 📌 Sematkan", callback_data=f"d:pin:{no}"),
             Btn("✏️ Pesan", callback_data=f"d:pesan:{no}")],
            [Btn("🚀 Kirim Sekarang", callback_data=f"d:kirim:{no}"),
             Btn(f"⏰ Jadwalkan {zona()}", callback_data=f"d:jadwal:{no}")],
            [Btn("🔄 Muat Ulang", callback_data=f"d:lihat:{no}"),
             Btn("🗑 Hapus Draf", callback_data=f"d:buang:{no}")]]
    else:
        tempat = d["tujuan"] if d["status"] == "jadwal" else [c for c, _ in d["terkirim"]]
        baris.append("Tujuan:\n" + "\n".join(f"▪️ {esc(nama.get(c, c))}" for c in tempat))
        if d["status"] == "jadwal":
            baris.append(f"⏰ Waktu pengiriman: <b>{jam(d['waktu'])}</b>")
            tombol = [[Btn("✖️ Batalkan Jadwal", callback_data=f"d:batal:{no}")]]
        elif d["status"] == "tayang":
            baris.append("<i>Bila kuota sudah habis, tekan Tandai Habis agar tombol klaim ditutup.</i>")
            tombol = [[Btn("🏁 Tandai Habis", callback_data=f"d:habis:{no}")],
                      [Btn("🗑 Tarik dari Semua Tujuan", callback_data=f"d:tarik:{no}")]]
    tombol.append([Btn("⬅️ Kembali", callback_data=f"d:daftar:{jenis}" if jenis else "d:panel")])
    judul = f" {JENIS[jenis][1].upper()}" if jenis else ""
    return kartu(f"🎁 DAGET{judul} #{no}", *baris), InlineKeyboardMarkup(tombol)


# ── Kartu di grup / channel ───────────────────────────────────────────
def kartu_publik(d):
    baris = [f"<blockquote>{esc(d['pesan'])}</blockquote>"] if d["pesan"] else []
    baris += ["⚡ <b>Siapa cepat, dia dapat.</b>\nKuota penerima terbatas.",
              f"⌛ Berlaku paling lambat:\n<b>{jam(d['dibuat'] + MASA_AKTIF)}</b>",
              "🔐 <i>Klaim hanya lewat tombol di bawah. Jangan pernah memberikan PIN atau OTP "
              "kepada siapa pun.</i>"]
    return kartu("🎁 DANA KAGET", *baris), InlineKeyboardMarkup(
        [[Btn("🎁 Klaim DANA Kaget", url=d["link"])]])


async def kirim(bot, no):
    """Kirim ke semua tujuan. Mengembalikan laporan per tujuan."""
    d = data["daget"][no]
    d["status"] = "mengirim"  # ditandai sebelum await, agar tidak terkirim dua kali
    simpan()
    nama, laporan = daftar_tujuan(), []
    teks, tombol = kartu_publik(d)
    for cid in d["tujuan"]:
        if cid not in nama:
            laporan.append(f"❌ {cid}: sudah tidak terdaftar")
            continue
        try:
            pesan = await bot.send_message(int(cid), teks, reply_markup=tombol,
                                           link_preview_options=TANPA_PRATINJAU)
        except TelegramError as e:
            laporan.append(f"❌ {esc(nama[cid])}: {alasan_telegram(e)}")
            continue
        d["terkirim"].append([cid, pesan.message_id])
        simpan()
        catatan = ""
        if d["pin"]:
            try:
                await bot.pin_chat_message(int(cid), pesan.message_id)
            except TelegramError:
                catatan = " (terkirim, tetapi gagal disematkan: periksa izin bot)"
        laporan.append(f"✅ {esc(nama[cid])}{catatan}")
    d["status"] = "tayang" if d["terkirim"] else "draf"
    simpan()
    return laporan


async def akhiri(bot, no, alasan):
    """Tutup tombol klaim di semua tujuan. Mengembalikan jumlah yang gagal diubah."""
    d = data["daget"][no]
    d["status"] = "selesai"
    simpan()
    gagal = 0
    teks = kartu("🏁 DANA KAGET BERAKHIR", alasan,
                 "Terima kasih atas partisipasinya. Nantikan kesempatan berikutnya.")
    for cid, mid in d["terkirim"]:
        try:
            await bot.edit_message_text(teks, chat_id=int(cid), message_id=mid, reply_markup=None)
        except BadRequest as e:
            if "not found" not in e.message.lower() and "not modified" not in e.message.lower():
                gagal += 1
        except TelegramError:
            gagal += 1
        if d["pin"]:
            try:
                await bot.unpin_chat_message(int(cid), mid)
            except TelegramError:
                pass  # sematan sudah dilepas
    return gagal


async def tarik(bot, no):
    """Hapus kartu dari semua tujuan."""
    d = data["daget"][no]
    d["status"] = "selesai"
    simpan()
    sisa = []
    for cid, mid in d["terkirim"]:
        try:
            await bot.delete_message(int(cid), mid)
        except BadRequest as e:
            if "not found" not in e.message.lower():
                sisa.append([cid, mid])
        except TelegramError:
            sisa.append([cid, mid])
    if sisa:  # yang tidak bisa dihapus (mis. lewat 48 jam) ditutup tombolnya
        d["terkirim"] = sisa
        await akhiri(bot, no, "Daget ini telah ditutup oleh pengelola.")
    return len(sisa)


# ── Perintah, tempelan link, dan jawaban ──────────────────────────────
async def _tampil_baru(chat, uid, isi, jenis=None):
    no, tolak = buat(uid, isi, jenis)
    if tolak:
        return await chat.send_message(kartu("❌ DAGET BELUM DIBUAT", tolak))
    teks, tombol = rincian(no)
    await chat.send_message(teks, reply_markup=tombol, link_preview_options=TANPA_PRATINJAU)


@owner
async def daget(update, ctx):
    msg, chat, user = update.effective_message, update.effective_chat, update.effective_user
    if chat.type != "private":
        # menu daget hanya di chat pribadi; perintah di grup dihapus agar link tidak terlihat
        try:
            await msg.delete()
        except TelegramError:
            pass
        try:
            await ctx.bot.send_message(user.id, kartu(
                "ℹ️ DAGET", "Fitur daget hanya tersedia di chat pribadi ini. Kirim /daget."))
        except TelegramError:
            pass
        return
    isi = isi_perintah(msg).strip()
    if isi:
        return await _tampil_baru(chat, user.id, isi)
    teks, tombol = panel()
    await chat.send_message(teks, reply_markup=tombol)


async def tempel(update, ctx):
    user = update.effective_user
    if user and user.id in OWNERS:
        await _tampil_baru(update.effective_chat, user.id, update.effective_message.text.strip())


async def _tanya(chat, uid, jenis, no, judul, petunjuk, contoh):
    pesan = await chat.send_message(
        kartu(judul, petunjuk, f"<b>{PENANDA}.</b>"),
        reply_markup=ForceReply(input_field_placeholder=contoh))
    data["tanya"][f"{chat.id}:{pesan.message_id}"] = [uid, jenis, no]
    simpan()


async def jawab(update, ctx):
    msg, user, chat = update.message, update.effective_user, update.effective_chat
    if not msg or not user or user.id not in OWNERS or not msg.reply_to_message:
        return
    kunci = f"{chat.id}:{msg.reply_to_message.message_id}"
    if kunci not in data["tanya"] or data["tanya"][kunci][0] != user.id:
        return
    _, jenis, no = data["tanya"][kunci]
    isi = msg.text.strip()
    if jenis == "baru":
        data["tanya"].pop(kunci)
        return await _tampil_baru(chat, user.id, isi, no)  # isian "baru" menyimpan jenisnya
    d = data["daget"].get(no)
    if not d or d["status"] != "draf":
        data["tanya"].pop(kunci)
        simpan()
        return await balas(update, "ℹ️ INFORMASI", "Draf tersebut sudah tidak tersedia.")
    if jenis == "pesan":
        if len(isi) > MAKS_PESAN:
            return await balas(update, "ℹ️ TERLALU PANJANG",
                               f"Maksimal {MAKS_PESAN} karakter. Balas kembali pertanyaan tadi.")
        d["pesan"] = "" if isi == "-" else isi
    else:
        cocok = RE_WAKTU.fullmatch(isi)
        try:
            t = waktu_kirim(cocok, datetime.now(TZ)).timestamp() if cocok else None
        except ValueError:
            t = None
        if not t:
            return await balas(update, "ℹ️ FORMAT BELUM SESUAI",
                               f"Contoh: <code>20:00 {zona()}</code> atau <code>25/01 08:00 {zona()}</code>. "
                               "Silakan balas kembali pertanyaan sebelumnya.")
        if t >= d["dibuat"] + MASA_AKTIF:
            return await balas(update, "ℹ️ MELEWATI MASA BERLAKU",
                               f"Waktu kirim harus sebelum <b>{jam(d['dibuat'] + MASA_AKTIF)}</b>.")
        if not d["tujuan"]:
            return await balas(update, "ℹ️ TUJUAN BELUM DIPILIH", "Pilih tujuan pada draf terlebih dahulu.")
        d["waktu"], d["status"] = t, "jadwal"
    data["tanya"].pop(kunci)
    simpan()
    teks, tombol = rincian(no)
    await chat.send_message(teks, reply_markup=tombol)


# ── Tombol ────────────────────────────────────────────────────────────
async def _edit(q, teks, tombol):
    try:
        await q.edit_message_text(teks, reply_markup=tombol, link_preview_options=TANPA_PRATINJAU)
    except BadRequest as e:
        if "not modified" not in e.message.lower():
            raise


# tindakan -> status yang diperbolehkan
SYARAT = {"jenis": "draf", "tujuan": "draf", "pin": "draf", "pesan": "draf", "kirim": "draf", "jadwal": "draf",
          "semua": "draf",
          "buang": "draf", "batal": "jadwal", "habis": "tayang", "tarik": "tayang"}


async def klik_daget(update, ctx):
    q, chat = update.callback_query, update.effective_chat
    uid = q.from_user.id
    if uid not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    if chat.type != "private":
        return await q.answer("Fitur daget hanya tersedia di chat pribadi.", show_alert=True)
    aksi, *arg = q.data.split(":")[1:]
    try:
        if aksi == "panel":
            await q.answer()
            return await _edit(q, *panel())
        if aksi in ("menu", "daftar"):
            await q.answer()
            if not arg or arg[0] not in JENIS:  # tombol dari versi lama
                return await _edit(q, *panel())
            return await _edit(q, *(panel_jenis if aksi == "menu" else halaman_daftar)(arg[0]))
        if aksi == "baru":
            await q.answer()
            if not arg or arg[0] not in JENIS:
                return await _edit(q, *panel())
            return await _tanya(chat, uid, "baru", arg[0], f"➕ BUAT DAGET {JENIS[arg[0]][1].upper()}",
                                "Tempel link DANA Kaget. Pesan pengantar boleh ditulis setelahnya.",
                                "https://link.dana.id/…")
        no = arg[0]
        d = data["daget"].get(no)
        if not d:
            return await q.answer("Daget tidak ditemukan.", show_alert=True)
        if aksi in SYARAT and d["status"] != SYARAT[aksi]:
            await q.answer("Status daget sudah berubah.", show_alert=True)
            return await _edit(q, *rincian(no))
        if aksi == "jenis" and arg[1] in JENIS:
            ada = kembar(d["link"], arg[1], kecuali=no)
            if ada:
                return await q.answer(f"Link ini sudah terdaftar sebagai Daget #{ada}.", show_alert=True)
            d["jenis"], d["tujuan"] = arg[1], []
        jenis = d.get("jenis")
        if aksi in ("semua", "tujuan", "kirim", "jadwal") and not jenis:
            await q.answer("Pilih dulu: untuk grup, saluran, atau keduanya.", show_alert=True)
            return await _edit(q, *rincian(no))
        if aksi == "semua" and arg[1:] and arg[1] in bagian(jenis):
            ids = per_jenis()[arg[1]]
            lengkap = all(c in d["tujuan"] for c in ids)
            d["tujuan"] = [c for c in d["tujuan"] if c not in ids] + ([] if lengkap else ids)
        if aksi in ("kirim", "jadwal"):
            if not d["tujuan"]:
                return await q.answer("Pilih minimal satu tujuan.", show_alert=True)
            if belum_lengkap(d):
                return await q.answer("Pilih minimal satu grup dan satu saluran.", show_alert=True)
            if time.time() >= d["dibuat"] + MASA_AKTIF:
                return await q.answer("Link sudah melewati 24 jam. Buat DANA Kaget baru.", show_alert=True)
        if aksi == "tujuan" and arg[1] in boleh(jenis):
            d["tujuan"] = [c for c in d["tujuan"] if c != arg[1]] if arg[1] in d["tujuan"] \
                else d["tujuan"] + [arg[1]]
        elif aksi == "pin":
            d["pin"] = not d["pin"]
        elif aksi == "pesan":
            await q.answer()
            return await _tanya(chat, uid, "pesan", no, "✏️ PESAN PENGANTAR",
                                "Tulis pesan pengantar, atau <code>-</code> untuk mengosongkan.",
                                "Rezeki hari ini, semoga bermanfaat.")
        elif aksi == "jadwal":
            await q.answer()
            return await _tanya(chat, uid, "jadwal", no, f"⏰ JADWALKAN DAGET ({zona()})",
                                f"Silakan tentukan waktu pengiriman dalam {zona()}.\n"
                                f"Contoh: <code>20:00 {zona()}</code> atau <code>25/01 08:00 {zona()}</code>.",
                                f"20:00 {zona()}")
        elif aksi == "kirim":
            await q.answer("📤 Mengirim…")
            laporan = await kirim(ctx.bot, no)
            await _edit(q, *rincian(no))
            return await chat.send_message(kartu(f"📤 HASIL PENGIRIMAN #{no}", "\n".join(laporan)))
        elif aksi == "batal":
            d["status"], d["waktu"] = "draf", None
        elif aksi == "buang":
            del data["daget"][no]
            simpan()
            await q.answer("🗑 Draf dihapus")
            return await _edit(q, *(halaman_daftar(jenis) if jenis else panel()))
        elif aksi in ("habis", "tarik"):
            await q.answer("⏳ Diproses…")
            gagal = await (akhiri(ctx.bot, no, "Kuota telah habis diklaim.") if aksi == "habis"
                           else tarik(ctx.bot, no))
            await _edit(q, *rincian(no))
            if gagal:
                await chat.send_message(kartu("⚠️ PERHATIAN", f"{gagal} pesan tidak dapat "
                                              + ("diubah." if aksi == "habis" else "dihapus.")
                                              + " Periksa izin admin bot."))
            return
        simpan()
        await q.answer()
        await _edit(q, *rincian(no))
    except TelegramError as e:
        log.warning("Tombol daget gagal: %s", e.message)
        try:
            await chat.send_message(kartu("❌ GAGAL", esc(e.message)))
        except TelegramError:
            pass


async def cek_daget(ctx):
    """Kirim daget terjadwal dan tutup daget yang sudah lewat masa berlaku."""
    for no in list(data["daget"]):
        d = data["daget"].get(no)
        if not d:
            continue
        sekarang, hasil = time.time(), None
        if d["status"] == "draf" and sekarang >= d["dibuat"] + MASA_AKTIF:
            d["status"] = "selesai"  # link sudah kedaluwarsa, draf ditutup
            simpan()
            continue
        if d["status"] == "tayang" and sekarang >= d["dibuat"] + MASA_AKTIF:
            await akhiri(ctx.bot, no, "Masa berlaku telah berakhir.")
            hasil = "Masa berlaku berakhir. Tombol klaim telah ditutup."
        elif d["status"] == "jadwal" and sekarang >= d["waktu"]:
            if sekarang - d["waktu"] > BATAS_TELAT or sekarang >= d["dibuat"] + MASA_AKTIF:
                d["status"], d["waktu"] = "draf", None
                simpan()
                hasil = "Tidak dikirim: jadwal terlewat saat bot tidak aktif. Daget kembali menjadi draf."
            else:
                hasil = "\n".join(await kirim(ctx.bot, no))
        if hasil:
            try:
                await ctx.bot.send_message(d["uid"], kartu(f"🎁 DAGET #{no}", hasil))
            except TelegramError as e:
                log.warning("Laporan daget gagal: %s", e.message)
