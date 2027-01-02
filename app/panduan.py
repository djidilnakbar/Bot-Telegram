"""Teks panduan: perintah -> (keterangan, contoh)."""
from datetime import datetime

from app.config import TZ

ZONA = datetime.now(TZ).tzname()  # WIB untuk Asia/Jakarta

KATEGORI = {
    "grup": ("👥 PENGATURAN GRUP", ["jadwal", "buka", "tutup", "sambut", "pengumuman", "pin", "unpin", "unpinall"]),
    "mod": ("🔨 MODERASI", ["ban", "unban", "kick", "mute", "unmute"]),
    "bersih": ("🗑 HAPUS PESAN", ["hapus", "purge", "hapususer", "hapussemua"]),
    "keluar": ("🚪 BLOKIR SAAT KELUAR", ["blokirkeluar", "terblokir"]),
    "balas": ("↩️ BALAS VIA TAUTAN (chat pribadi)", ["balas"]),
    "daget": ("🎁 DAGET (chat pribadi)", ["daget"]),
    "alat": ("🧰 ALAT", ["simpan", "catatan", "lihat", "hapuscatatan", "hitung"]),
}

PANDUAN = {
    "grup": ("Menampilkan dan memilih grup aktif.", ["/grup"]),
    "daget": ("Membagikan DANA Kaget ke grup. Link juga dapat langsung ditempel.", ["/daget", "/daget https://link.dana.id/kaget?c=xxxx Rezeki hari ini"]),
    "tambahgrup": ("Mendaftarkan grup yang belum muncul di daftar.", ["/tambahgrup https://t.me/c/1234567890/15", "/tambahgrup @namagrup"]),
    "blokirkeluar": ("Blokir otomatis anggota grup yang keluar sendiri (on/off).", ["/blokirkeluar on", "/blokirkeluar off"]),
    "terblokir": ("Panel dan daftar anggota yang diblokir otomatis.", ["/terblokir"]),
    "balas": ("Membalas pesan grup memakai Salin Tautan. Tautan juga dapat langsung ditempel tanpa perintah.", ["/balas https://t.me/namagrup/15 Terima kasih.", "/balas https://t.me/c/1234567890/15", "https://t.me/namagrup/15"]),
    "jadwal": (f"Mengatur jadwal buka dan tutup grup setiap hari dalam {ZONA}.", [f"/jadwal 07:00 - 23:00 {ZONA}", "/jadwal off"]),
    "buka": ("Membuka grup sekarang.", ["/buka"]),
    "tutup": ("Menutup grup sekarang.", ["/tutup"]),
    "sambut": ("Mengatur sambutan anggota baru (on/off).", ["/sambut on"]),
    "pengumuman": ("Mengirim dan menyematkan pengumuman.", ["/pengumuman Rapat malam ini pukul 20.00 " + ZONA]),
    "pin": ("Menyematkan pesan yang dibalas.", ["/pin"]),
    "unpin": ("Melepas sematan.", ["/unpin"]),
    "unpinall": ("Melepas seluruh sematan.", ["/unpinall"]),
    "hapus": ("Menghapus pesan yang dibalas, atau sejumlah pesan terakhir.", ["/hapus  (balas pesan)", "/hapus 20"]),
    "purge": ("Menghapus pesan yang dibalas hingga pesan terbaru.", ["/purge  (balas pesan)"]),
    "hapususer": ("Menghapus pesan milik satu anggota (48 jam terakhir).", ["/hapususer  (balas pesan)", "/hapususer @username", "/hapususer 123456789"]),
    "hapussemua": ("Menghapus seluruh pesan grup, dengan konfirmasi.", ["/hapussemua"]),
    "ban": ("Mengeluarkan dan memblokir anggota.", ["/ban @username", "/ban 123456789", "/ban  (balas pesan)"]),
    "unban": ("Mencabut blokir anggota.", ["/unban @username", "/unban 123456789", "/unban  (balas pesan)"]),
    "kick": ("Mengeluarkan anggota; dapat bergabung kembali.", ["/kick @username", "/kick 123456789", "/kick  (balas pesan)"]),
    "mute": ("Membatasi pengiriman pesan (m = menit, j = jam, h = hari).", ["/mute @username 10m", "/mute 123456789 10m", "/mute 10m  (balas pesan)"]),
    "unmute": ("Memulihkan hak mengirim pesan.", ["/unmute @username", "/unmute 123456789", "/unmute  (balas pesan)"]),
    "simpan": ("Menyimpan catatan. Gunakan tanda | bila judul lebih dari satu kata.", ["/simpan aturan Dilarang spam dan promosi.", f"/simpan jam operasional | Buka pukul 07.00 {ZONA}", "/simpan info  (balas pesan)"]),
    "catatan": ("Menampilkan daftar catatan.", ["/catatan"]),
    "lihat": ("Membaca isi catatan.", ["/lihat aturan"]),
    "hapuscatatan": ("Menghapus catatan.", ["/hapuscatatan aturan"]),
    "hitung": ("Kalkulator. Dapat juga diketik langsung: 1 + 1 =", ["/hitung 12 x (3 + 4)"]),
}

# ikon tiap perintah, dipakai di halaman kategori dan Semua Menu
IKON = {
    "grup": "🎯",
    "daget": "🎁",
    "jadwal": "⏰",
    "buka": "🔓",
    "tutup": "🔒",
    "sambut": "👋",
    "pengumuman": "📢",
    "pin": "📌",
    "unpin": "📍",
    "unpinall": "🧷",
    "hapus": "🔢",
    "purge": "🧹",
    "hapususer": "👤",
    "hapussemua": "🗑",
    "ban": "⛔",
    "unban": "✅",
    "kick": "🚪",
    "mute": "🔇",
    "unmute": "🔊",
    "balas": "↩️",
    "tambahgrup": "🔗",
    "blokirkeluar": "👥",
    "terblokir": "📋",
    "simpan": "💾",
    "catatan": "🗒",
    "lihat": "🔍",
    "hapuscatatan": "❌",
    "hitung": "🧮",
}
