"""Teks panduan: perintah -> (keterangan, contoh)."""

KATEGORI = {
    "aman": ("🛡 KEAMANAN", ["antilink", "antipromo", "antispam", "tambahkata", "hapuskata", "daftarkata", "status"]),
    "grup": ("⏰ PENGATURAN GRUP", ["jadwal", "buka", "tutup", "sambut", "pengumuman", "pin", "unpin", "unpinall"]),
    "mod": ("🔨 MODERASI", ["ban", "unban", "kick", "mute", "unmute", "resetwarn"]),
    "alat": ("🧰 ALAT", ["simpan", "catatan", "lihat", "hapuscatatan", "hitung"]),
}

PANDUAN = {
    "antilink": ("Hapus semua link (on/off).", ["/antilink on"]),
    "antipromo": ("Hapus pesan promosi (on/off).", ["/antipromo on"]),
    "antispam": ("Bisukan pengirim spam (on/off).", ["/antispam on"]),
    "tambahkata": ("Tambah kata terlarang.", ["/tambahkata open jasa"]),
    "hapuskata": ("Hapus kata terlarang.", ["/hapuskata jasa"]),
    "daftarkata": ("Lihat semua kata terlarang.", ["/daftarkata"]),
    "status": ("Lihat pengaturan grup.", ["/status"]),
    "jadwal": ("Buka dan tutup grup otomatis (WIB).", ["/jadwal 06:00 22:00", "/jadwal off"]),
    "buka": ("Buka grup sekarang.", ["/buka"]),
    "tutup": ("Tutup grup sekarang.", ["/tutup"]),
    "sambut": ("Sapaan member baru (on/off).", ["/sambut on"]),
    "pengumuman": ("Kirim dan sematkan pengumuman.", ["/pengumuman Rapat malam ini pukul 20.00"]),
    "pin": ("Balas sebuah pesan untuk menyematkannya.", ["/pin"]),
    "unpin": ("Lepas sematan.", ["/unpin"]),
    "unpinall": ("Lepas semua sematan.", ["/unpinall"]),
    "ban": ("Keluarkan dan blokir. Balas pesan atau pakai ID.", ["/ban 123456789"]),
    "unban": ("Buka blokir.", ["/unban 123456789"]),
    "kick": ("Keluarkan, boleh bergabung lagi.", ["/kick 123456789"]),
    "mute": ("Bisukan: m = menit, j = jam, h = hari.", ["/mute 123456789 10m", "/mute 123456789 2j"]),
    "unmute": ("Cabut bisu.", ["/unmute 123456789"]),
    "resetwarn": ("Hapus peringatan.", ["/resetwarn 123456789"]),
    "simpan": ("Simpan catatan.", ["/simpan aturan Dilarang spam"]),
    "catatan": ("Lihat daftar catatan.", ["/catatan"]),
    "lihat": ("Baca catatan.", ["/lihat aturan"]),
    "hapuscatatan": ("Hapus catatan.", ["/hapuscatatan aturan"]),
    "hitung": ("Kalkulator. Bisa juga ketik: 1 + 1 =", ["/hitung 12 x (3 + 4)"]),
}
