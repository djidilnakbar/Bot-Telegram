"""Teks panduan: perintah -> (keterangan, contoh)."""

KATEGORI = {
    "aman": ("🛡 KEAMANAN", ["antilink", "antipromo", "antispam", "tambahkata", "hapuskata", "daftarkata", "status"]),
    "grup": ("⏰ PENGATURAN GRUP", ["jadwal", "buka", "tutup", "sambut", "pengumuman", "pin", "unpin", "unpinall"]),
    "mod": ("🔨 MODERASI", ["hapus", "hapussemua", "ban", "unban", "kick", "mute", "unmute", "resetwarn"]),
    "alat": ("🧰 ALAT", ["simpan", "catatan", "lihat", "hapuscatatan", "hitung"]),
}

PANDUAN = {
    "hapus": ("Hapus pesan.", ["/hapus  (balas pesan)", "/hapus 20"]),
    "hapussemua": ("Bersihkan semua pesan.", ["/hapussemua", "/hapussemua  (balas pesan awal)"]),
    "antilink": ("Hapus semua link (on/off).", ["/antilink on"]),
    "antipromo": ("Hapus pesan promosi (on/off).", ["/antipromo on"]),
    "antispam": ("Bisukan pengirim spam (on/off).", ["/antispam on"]),
    "tambahkata": ("Tambah kata terlarang.", ["/tambahkata open jasa"]),
    "hapuskata": ("Hapus kata terlarang.", ["/hapuskata jasa"]),
    "daftarkata": ("Lihat semua kata terlarang.", ["/daftarkata"]),
    "status": ("Lihat pengaturan grup.", ["/status"]),
    "jadwal": ("Buka dan tutup grup otomatis setiap hari.", ["/jadwal 07:00 - 23:00", "/jadwal off"]),
    "buka": ("Buka grup sekarang.", ["/buka"]),
    "tutup": ("Tutup grup sekarang.", ["/tutup"]),
    "sambut": ("Sapaan member baru (on/off).", ["/sambut on"]),
    "pengumuman": ("Kirim dan sematkan pengumuman.", ["/pengumuman Rapat malam ini pukul 20.00"]),
    "pin": ("Balas sebuah pesan untuk menyematkannya.", ["/pin"]),
    "unpin": ("Lepas sematan.", ["/unpin"]),
    "unpinall": ("Lepas semua sematan.", ["/unpinall"]),
    "ban": ("Keluarkan dan blokir.", ["/ban @username", "/ban 123456789", "/ban  (balas pesan)"]),
    "unban": ("Buka blokir.", ["/unban @username", "/unban 123456789", "/unban  (balas pesan)"]),
    "kick": ("Keluarkan, boleh bergabung lagi.", ["/kick @username", "/kick 123456789", "/kick  (balas pesan)"]),
    "mute": ("Bisukan: m = menit, j = jam, h = hari.", ["/mute @username 10m", "/mute 123456789 10m", "/mute 10m  (balas pesan)"]),
    "unmute": ("Cabut bisu.", ["/unmute @username", "/unmute 123456789", "/unmute  (balas pesan)"]),
    "resetwarn": ("Hapus peringatan.", ["/resetwarn @username", "/resetwarn 123456789", "/resetwarn  (balas pesan)"]),
    "simpan": ("Simpan catatan.", ["/simpan aturan Dilarang spam"]),
    "catatan": ("Lihat daftar catatan.", ["/catatan"]),
    "lihat": ("Baca catatan.", ["/lihat aturan"]),
    "hapuscatatan": ("Hapus catatan.", ["/hapuscatatan aturan"]),
    "hitung": ("Kalkulator. Bisa juga ketik: 1 + 1 =", ["/hitung 12 x (3 + 4)"]),
}
