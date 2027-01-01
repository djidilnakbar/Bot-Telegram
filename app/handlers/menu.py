"""Beranda, halaman kategori, dan tombol yang menjalankan setiap perintah."""
import json
from types import SimpleNamespace

from telegram import ForceReply, InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app import jarak
from app.handlers import channel as kanal
from app.config import OWNERS, ROOT
from app.database import grup, save
from app.panduan import KATEGORI, PANDUAN
from app.utils import blok, esc, kartu, nama, owner

AKSES = ("🔒 AKSES TERBATAS\n\nMohon maaf, tombol ini hanya dapat digunakan "
         "oleh pengelola bot.")

# tombol yang langsung menjalankan perintah
LANGSUNG = {
    "daftarkata": "🚫 Daftar Kata", "status": "📊 Status Grup",
    "buka": "🔓 Buka Grup", "tutup": "🔒 Tutup Grup",
    "unpin": "📍 Lepas Sematan", "unpinall": "🧹 Lepas Semua",
    "hapussemua": "🗑 Hapus Semua", "channel": "📢 Pilih Channel",
    "lepaschannel": "➖ Lepas Channel", "unpinchannel": "📍 Lepas Sematan",
    "hapussemuapost": "🗑 Hapus Semua", "catatan": "🗒 Daftar Catatan",
    "antrian": "🗓 Antrian", "infochannel": "📈 Info Channel",
}
SAKLAR = {"antilink": "Anti Tautan", "antipromo": "Anti Promosi",
          "antispam": "Anti Spam", "sambut": "Sambutan", "anticulik": "Anti Culik"}
# tombol yang meminta isian: (label, petunjuk)
ISIAN = {
    "tambahkata": ("➕ Tambah Kata", "Kata yang akan dilarang."),
    "hapuskata": ("➖ Hapus Kata", "Kata yang akan dikeluarkan dari daftar."),
    "jadwal": ("⏰ Atur Jadwal", "Jam buka dan tutup, contoh: 07:00 - 23:00"),
    "pengumuman": ("📢 Pengumuman", "Isi pengumuman."),
    "hapus": ("🔢 Hapus Sejumlah", "Jumlah pesan yang dihapus, contoh: 20"),
    "hapususer": ("👤 Hapus per Anggota", "@username atau ID anggota."),
    "ban": ("⛔ Blokir", "@username atau ID anggota."),
    "unban": ("✅ Buka Blokir", "@username atau ID anggota."),
    "kick": ("🚪 Keluarkan", "@username atau ID anggota."),
    "mute": ("🔇 Bisukan", "@username atau ID, lalu durasi. Contoh: @budi 10m"),
    "unmute": ("🔊 Cabut Bisu", "@username atau ID anggota."),
    "resetwarn": ("🧽 Reset Peringatan", "@username atau ID anggota."),
    "tambahchannel": ("➕ Tambah Channel", "@username channel atau ID yang diawali -100."),
    "post": ("📝 Posting", "Kirim isi posting (teks, foto, atau video)."),
    "postpin": ("📌 Post + Sematkan", "Kirim isi posting (teks, foto, atau video)."),
    "hapuspost": ("🔢 Hapus Posting", "Jumlah posting yang dihapus, contoh: 5"),
    "jadwalpost": ("🗓 Jadwalkan", "Langsung ketik waktu lalu isi posting, tanpa perintah.\n\n"
                   "Hari ini/besok: 20:00 Selamat malam.\n"
                   "Tanggal tertentu: 25/01 08:00 Info penting."),
    "batalpost": ("✖️ Batal Jadwal", "Nomor jadwal, contoh: 1"),
    "editpost": ("✏️ Edit Posting", "Nomor atau tautan posting, lalu teks baru."),
    "polling": ("📊 Polling", "Pertanyaan | Pilihan 1 | Pilihan 2"),
    "tandatangan": ("✍️ Tanda Tangan", "Teks penutup, atau off untuk mematikan."),
    "sambutchannel": ("👋 Sapaan Channel", "on atau off"),
    "simpan": ("💾 Simpan Catatan", "Judul lalu isi, contoh: aturan Dilarang spam."),
    "lihat": ("🔍 Baca Catatan", "Judul catatan."),
    "hapuscatatan": ("❌ Hapus Catatan", "Judul catatan."),
    "hitung": ("🧮 Kalkulator", "Perhitungan, contoh: 12 x (3 + 4)"),
}
# perintah yang harus membalas pesan tertentu
BALASAN = {"pin": "📌 Sematkan", "purge": "🧹 Bersihkan"}
KHUSUS_GRUP = ("tambahkata", "hapuskata", "jadwal", "pengumuman", "hapus", "hapususer",
               "ban", "unban", "kick", "mute", "unmute", "resetwarn")
KHUSUS_PRIBADI = ("tambahchannel", "post", "postpin", "hapuspost", "jadwalpost", "batalpost",
                  "editpost", "polling", "tandatangan", "sambutchannel")
SALIN = ("post", "postpin")  # isian disalin utuh, termasuk media dan format
CONTOH = {"jadwalpost": "20:00 Selamat malam", "jadwal": "07:00 - 23:00"}  # teks bayangan kolom ketik
TANDA = "silakan balas pesan ini"
MAKS_ISIAN = 200

# pertanyaan yang menunggu balasan, disimpan agar tetap berlaku setelah bot dimulai ulang
BERKAS_ISIAN = ROOT / "isian.json"
try:
    antre = json.loads(BERKAS_ISIAN.read_text("utf-8"))
except (OSError, ValueError):
    antre = {}


def simpan_isian():
    for kunci in list(antre)[:-MAKS_ISIAN]:
        del antre[kunci]
    tmp = BERKAS_ISIAN.with_suffix(".tmp")
    tmp.write_text(json.dumps(antre), "utf-8")
    tmp.replace(BERKAS_ISIAN)


async def tanyakan(chat, user, cmd, topik, sesi=None, ulang=None):
    """Kirim pertanyaan; hanya balasan atas pesan ini dari penanya yang diproses."""
    label, petunjuk = ISIAN[cmd]
    baris = [f"⚠️ <b>{ulang}</b>"] if ulang else []
    tanya = await chat.send_message(
        kartu(label.upper(), *baris, f"{nama(user)}, <b>{TANDA}</b>.", esc(petunjuk)),
        reply_markup=ForceReply(selective=True, input_field_placeholder=CONTOH.get(cmd)),
        message_thread_id=topik)
    antre[f"{chat.id}:{tanya.message_id}"] = [user.id, cmd, sesi or f"{chat.id}:{tanya.message_id}"]
    simpan_isian()

# tindakan di grup; selain ini adalah pengaturan di chat pribadi
DI_GRUP = jarak.HANYA_DI_GRUP
NAMA_KATEGORI = {"aman": "🛡 Keamanan", "grup": "⏰ Grup", "mod": "🔨 Moderasi",
                 "alat": "🧰 Alat", "bersih": "🗑 Hapus Pesan", "channel": "📢 Channel"}


def isi(kunci, chat):
    """Perintah pada satu kategori yang ditampilkan di jenis chat ini."""
    pribadi = chat.type == "private"
    return [c for c in KATEGORI[kunci][1] if (c in DI_GRUP) != pribadi]


def utama(chat):
    satu = [Btn("📌 Sematan" if k == "grup" and chat.type != "private" else label,
                callback_data=f"m:{k}") for k, label in NAMA_KATEGORI.items() if isi(k, chat)]
    baris = [satu[i:i + 2] for i in range(0, len(satu), 2)]
    baris.append([Btn("📋 Semua Menu", callback_data="m:semua")])
    if chat.type == "private":
        baris.append([Btn("👥 Pilih Grup", callback_data="x:grup")])
    return InlineKeyboardMarkup(baris)


def tombol(kunci, chat):
    if kunci not in KATEGORI:
        return utama(chat)
    satu, baris = [], []
    for cmd in isi(kunci, chat):
        if cmd in SAKLAR:
            # satu tombol: hijau = aktif, merah = nonaktif; ditekan untuk membalik
            gid = jarak.aktif(chat.id) if chat.type == "private" else chat.id
            if gid:
                aktif = grup(gid)[cmd]
                satu.append(Btn(f"{'🟢' if aktif else '🔴'} {SAKLAR[cmd]}",
                                callback_data=f"x:{cmd}:{'off' if aktif else 'on'}"))
            else:
                satu.append(Btn(f"⚪ {SAKLAR[cmd]}", callback_data=f"x:{cmd}"))
            continue
        if cmd == "sambutchannel" and chat.type == "private":
            cid = kanal.aktif(chat.id)
            if cid:
                nyala = str(cid) not in kanal.data.get("sapa_mati", [])
                satu.append(Btn(f"{'🟢' if nyala else '🔴'} Sapaan Channel",
                                callback_data=f"x:{cmd}:{'off' if nyala else 'on'}"))
                continue
        label = LANGSUNG.get(cmd) or BALASAN.get(cmd) or ISIAN[cmd][0]
        satu.append(Btn(label, callback_data=f"x:{cmd}"))
        if cmd == "jadwal":
            satu.append(Btn("🚫 Matikan Jadwal", callback_data="x:jadwal:off"))
    baris += [satu[i:i + 2] for i in range(0, len(satu), 2)]
    baris.append([Btn("⬅️ Beranda", callback_data="m:beranda")])
    return InlineKeyboardMarkup(baris)


def halaman(kunci, chat):
    if kunci in KATEGORI:
        judul = KATEGORI[kunci][0]
        return kartu(judul, *map(blok, isi(kunci, chat)),
                     "<i>Tekan tombol di bawah untuk menjalankan perintah.</i>")
    if kunci == "semua":
        bagian = [f"<b>【 {judul} 】</b>\n" + "\n".join(f"/{c}" for c in isi(k, chat))
                  for k, (judul, _) in KATEGORI.items() if isi(k, chat)]
        return kartu("📋 DAFTAR SELURUH PERINTAH", *bagian)
    ket = ("Pengaturan grup dan channel. Tindakan seperti blokir dan bisukan ada di menu grup."
           if chat.type == "private" else
           "Tindakan moderasi. Pengaturan ada di chat pribadi dengan bot.")
    return kartu("🤖 PUSAT KENDALI GRUP", ket, "Silakan pilih kategori di bawah ini.")


@owner
async def menu(update, ctx):
    await update.effective_chat.send_message(halaman("beranda", update.effective_chat),
                                             reply_markup=utama(update.effective_chat))


async def _tampilkan(q, kunci, chat):
    try:
        await q.edit_message_text(halaman(kunci, chat), reply_markup=tombol(kunci, chat))
    except TelegramError:
        pass  # halaman sama ditekan dua kali


async def klik_menu(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer(AKSES, show_alert=True)
    await q.answer()
    await _tampilkan(q, q.data[2:], update.effective_chat)


class Pesan:
    """Pesan asli dengan sebagian isi diganti, agar tombol memakai fungsi perintah yang sama."""

    def __init__(self, asli, **ganti):
        self._asli = asli
        self.__dict__.update(ganti)

    def __getattr__(self, atribut):
        return getattr(self._asli, atribut)


async def jalankan(perintah, ctx, cmd, arg, asli, user, chat, balasan=None, entities=(),
                   dari_isian=False):
    pesan = Pesan(asli, text=f"/{cmd} {arg}".strip(), from_user=user, sender_chat=None,
                  reply_to_message=balasan, entities=entities,
                  dari_isian=dari_isian, gagal=False, salah=False)
    ctx.args = arg.split()
    await perintah[cmd](SimpleNamespace(effective_message=pesan, effective_user=user,
                                        effective_chat=chat, callback_query=None), ctx)
    return pesan


async def klik_perintah(update, ctx):
    q, chat = update.callback_query, update.effective_chat
    user = q.from_user
    if user.id not in OWNERS:
        return await q.answer(AKSES, show_alert=True)
    _, cmd, *arg = q.data.split(":")
    if chat.type == "private" and cmd in DI_GRUP:  # termasuk tombol dari menu lama
        return await q.answer("Tindakan ini dijalankan di grup. Kirim /menu di grup Anda.", show_alert=True)
    if chat.type != "private" and cmd not in DI_GRUP:
        return await q.answer("Pengaturan ini ada di chat pribadi dengan bot. Kirim /menu di sana.", show_alert=True)
    if cmd in BALASAN:
        return await q.answer(f"Balas pesan yang dituju, lalu ketik /{cmd}", show_alert=True)
    if not getattr(q.message, "date", None) or not q.message.date.timestamp():
        return await q.answer("Menu sudah kedaluwarsa. Silakan kirim /menu.", show_alert=True)
    if cmd in ISIAN and not arg:  # cek tempatnya sebelum bertanya, agar isian tidak sia-sia
        if cmd in KHUSUS_GRUP and chat.type == "private" and not jarak.aktif(user.id):
            return await q.answer("Pilih grup dulu lewat tombol Pilih Grup atau /grup.", show_alert=True)
        if cmd in KHUSUS_PRIBADI and chat.type != "private":
            return await q.answer("Fitur ini dijalankan lewat chat pribadi dengan bot.", show_alert=True)
    if cmd in ISIAN and not arg and chat.type != "private":
        # popup hanya terlihat oleh penekan tombol, sehingga grup tidak penuh pesan
        return await q.answer(f"{ISIAN[cmd][0]}\n\nKetik perintah:\n{PANDUAN[cmd][1][0]}"[:200], show_alert=True)
    if cmd in SAKLAR:
        gid = jarak.aktif(user.id) if chat.type == "private" else chat.id
        if not gid:
            return await q.answer("Pilih grup dulu lewat tombol Pilih Grup atau /grup.", show_alert=True)
        if arg in (["on"], ["off"]):
            # cukup popup dan warna tombol berubah; tidak ada pesan baru
            grup(gid)[cmd] = arg == ["on"]
            save()
            await q.answer(f"{'🟢' if arg == ['on'] else '🔴'} {SAKLAR[cmd]} "
                           f"{'diaktifkan' if arg == ['on'] else 'dinonaktifkan'}")
        else:
            await q.answer()
        return await _tampilkan(q, "grup" if cmd == "sambut" else "aman", chat)
    if cmd == "sambutchannel" and arg in (["on"], ["off"]) and chat.type == "private":
        cid = kanal.aktif(user.id)
        if cid:
            mati = [c for c in kanal.data.get("sapa_mati", []) if c != str(cid)]
            kanal.data["sapa_mati"] = mati + ([str(cid)] if arg == ["off"] else [])
            kanal.simpan_data()
            await q.answer(f"{'🟢' if arg == ['on'] else '🔴'} Sapaan Channel "
                           f"{'diaktifkan' if arg == ['on'] else 'dinonaktifkan'}")
            return await _tampilkan(q, "channel", chat)
    await q.answer()
    if cmd in ISIAN and not arg:
        topik = q.message.message_thread_id if q.message.is_topic_message else None
        return await tanyakan(chat, user, cmd, topik)
    await jalankan(ctx.bot_data["perintah"], ctx, cmd, " ".join(arg), q.message, user, chat)


async def terima_isian(update, ctx):
    """Proses isian yang diketik langsung sebagai balasan, tanpa perintah."""
    msg, user, chat = update.message, update.effective_user, update.effective_chat
    if not msg or not msg.reply_to_message or not user or user.id not in OWNERS \
            or chat.type != "private":  # isian lewat balasan hanya di chat pribadi
        return
    tanya = msg.reply_to_message
    kunci = f"{chat.id}:{tanya.message_id}"
    if kunci not in antre:
        pengirim = tanya.from_user
        if pengirim and pengirim.id == ctx.bot.id and TANDA in (tanya.text or ""):
            await msg.reply_text(kartu("ℹ️ PERMINTAAN SUDAH BERAKHIR",
                                       "Silakan buka /menu lalu tekan tombolnya kembali."))
        return
    uid, cmd, sesi = antre[kunci]
    if uid != user.id:
        return
    if cmd in SALIN:
        arg, balasan = "", msg
    elif not msg.text:
        return await msg.reply_text(kartu("ℹ️ INFORMASI", "Mohon balas pertanyaan tadi dengan pesan teks."))
    else:
        arg, balasan = msg.text.strip(), None
    # dikunci selama diproses agar satu isian tidak dijalankan dua kali
    simpanan = {k: v for k, v in antre.items() if v[2] == sesi}
    for k in simpanan:
        del antre[k]
    hasil = await jalankan(ctx.bot_data["perintah"], ctx, cmd, arg, msg, user, chat,
                           balasan, msg.entities, dari_isian=True)
    if hasil.gagal:  # belum berhasil: pertanyaan tetap bisa dibalas lagi
        antre.update(simpanan)
        topik = msg.message_thread_id if msg.is_topic_message else None
        return await tanyakan(chat, user, cmd, topik, sesi,
                              "Format belum sesuai." if hasil.salah else "Belum berhasil. Silakan coba lagi.")
    simpan_isian()
