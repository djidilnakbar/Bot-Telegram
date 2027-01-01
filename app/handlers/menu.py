"""Beranda, halaman kategori, dan tombol yang menjalankan setiap perintah."""
from types import SimpleNamespace

from telegram import ForceReply, InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS
from app.database import grup
from app.panduan import KATEGORI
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
          "antispam": "Anti Spam", "sambut": "Sambutan"}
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
    "jadwalpost": ("🗓 Jadwalkan", "Waktu lalu isi, contoh: 20:00 Selamat malam."),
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
SALIN = ("post", "postpin")  # isian disalin utuh, termasuk media dan format

UTAMA = InlineKeyboardMarkup([
    [Btn("🛡 Keamanan", callback_data="m:aman"), Btn("⏰ Grup", callback_data="m:grup")],
    [Btn("🔨 Moderasi", callback_data="m:mod"), Btn("🧰 Alat", callback_data="m:alat")],
    [Btn("🗑 Hapus Pesan", callback_data="m:bersih"), Btn("📢 Channel", callback_data="m:channel")],
    [Btn("📋 Semua Menu", callback_data="m:semua")],
])


def tombol(kunci, chat):
    if kunci not in KATEGORI:
        return UTAMA
    satu, baris = [], []
    for cmd in KATEGORI[kunci][1]:
        if cmd in SAKLAR:
            label = SAKLAR[cmd]
            if chat.type == "private":
                nyala = f"x:{cmd}:on"
                baris.append([Btn(f"🟢 {label}", callback_data=nyala),
                              Btn(f"🔴 {label}", callback_data=f"x:{cmd}:off")])
            else:
                aktif = grup(chat.id)[cmd]
                satu.append(Btn(f"{'🟢' if aktif else '🔴'} {label}",
                                callback_data=f"x:{cmd}:{'off' if aktif else 'on'}"))
            continue
        label = LANGSUNG.get(cmd) or BALASAN.get(cmd) or ISIAN[cmd][0]
        satu.append(Btn(label, callback_data=f"x:{cmd}"))
        if cmd == "jadwal":
            satu.append(Btn("🚫 Matikan Jadwal", callback_data="x:jadwal:off"))
    baris += [satu[i:i + 2] for i in range(0, len(satu), 2)]
    baris.append([Btn("⬅️ Beranda", callback_data="m:beranda")])
    return InlineKeyboardMarkup(baris)


def halaman(kunci):
    if kunci in KATEGORI:
        judul, daftar = KATEGORI[kunci]
        return kartu(judul, *map(blok, daftar),
                     "<i>Tekan tombol di bawah untuk menjalankan perintah.</i>")
    if kunci == "semua":
        bagian = [f"<b>【 {judul} 】</b>\n" + "\n".join(f"/{c}" for c in daftar)
                  for judul, daftar in KATEGORI.values()]
        return kartu("📋 DAFTAR SELURUH PERINTAH", *bagian)
    return kartu("🤖 PUSAT KENDALI GRUP", "Selamat datang di layanan moderasi grup.",
                 "Silakan pilih kategori di bawah ini.")


@owner
async def menu(update, ctx):
    await update.effective_chat.send_message(halaman("beranda"), reply_markup=UTAMA)


async def _tampilkan(q, kunci, chat):
    try:
        await q.edit_message_text(halaman(kunci), reply_markup=tombol(kunci, chat))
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


async def jalankan(perintah, ctx, cmd, arg, asli, user, chat, balasan=None, entities=()):
    pesan = Pesan(asli, text=f"/{cmd} {arg}".strip(), from_user=user, sender_chat=None,
                  reply_to_message=balasan, entities=entities)
    ctx.args = arg.split()
    await perintah[cmd](SimpleNamespace(effective_message=pesan, effective_user=user,
                                        effective_chat=chat, callback_query=None), ctx)


async def klik_perintah(update, ctx):
    q, chat = update.callback_query, update.effective_chat
    user = q.from_user
    if user.id not in OWNERS:
        return await q.answer(AKSES, show_alert=True)
    _, cmd, *arg = q.data.split(":")
    if cmd in BALASAN:
        return await q.answer(f"Balas pesan yang dituju, lalu ketik /{cmd}", show_alert=True)
    if not getattr(q.message, "date", None) or not q.message.date.timestamp():
        return await q.answer("Menu sudah kedaluwarsa. Silakan kirim /menu.", show_alert=True)
    await q.answer()
    if cmd in ISIAN and not arg:
        label, petunjuk = ISIAN[cmd]
        tanya = await chat.send_message(
            kartu(label.upper(), f"{nama(user)}, silakan <b>balas pesan ini</b>.", esc(petunjuk)),
            reply_markup=ForceReply(selective=True),
            message_thread_id=q.message.message_thread_id if q.message.is_topic_message else None)
        ctx.chat_data.setdefault("isian", {})[tanya.message_id] = (user.id, cmd)
        return
    await jalankan(ctx.bot_data["perintah"], ctx, cmd, " ".join(arg), q.message, user, chat)
    if cmd in SAKLAR:  # segarkan warna tombol
        await _tampilkan(q, "grup" if cmd == "sambut" else "aman", chat)


async def terima_isian(update, ctx):
    msg, user = update.message, update.effective_user
    if not msg or not msg.reply_to_message or not user:
        return
    antre = ctx.chat_data.get("isian", {})
    kunci = msg.reply_to_message.message_id
    if kunci not in antre or antre[kunci][0] != user.id:
        return
    cmd = antre.pop(kunci)[1]
    if cmd in SALIN:
        arg, balasan = "", msg
    elif not msg.text:
        antre[kunci] = (user.id, cmd)
        return await msg.reply_text(kartu("ℹ️ INFORMASI", "Mohon balas dengan pesan teks."))
    else:
        arg, balasan = msg.text.strip(), None
    await jalankan(ctx.bot_data["perintah"], ctx, cmd, arg, msg, user, update.effective_chat,
                   balasan, msg.entities)
