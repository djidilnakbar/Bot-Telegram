# Catatan Diskusi: Bot Telegram Moderasi Grup

> Untuk lanjut di akun lain: unggah `Bot-Telegram-daget.zip` dan `point.md` terbaru, lalu tulis "lanjutkan diskusi".

## Poin 1: Permintaan awal (1 Januari 2027)

- Bahasa: Python, bot Telegram.
- Fitur: sambutan member, antilink, anti promosi sangat ketat, catatan, kalkulator, anti spam, buka/tutup grup otomatis sesuai jam, pengumuman, sematkan pesan, ban, kick, bisukan, menu.
- Tampilan profesional, rapi, jarak 1 baris tiap item.
- Akses perintah hanya ID: 8292303373 dan 5129236824.

## Poin 2: Hasil versi 1

- File: `bot.py`, `requirements.txt` (data tersimpan di `data.json`).
- Zona waktu WIB.
- Anti promosi: link, pesan terusan, nomor telepon, kontak/story, via bot, kata promosi (bisa diubah).
- 3 peringatan = bisu 60 menit.
- Anti spam: lebih dari 5 pesan/8 detik atau pesan sama 3x/60 detik = bisu 10 menit.
- Owner dan admin grup tidak kena filter.
- Token tidak dicatat di sini. Ada di `bot.py`; disarankan diganti lewat @BotFather.

## Cara menjalankan (Termux / PC)

1. `pip install -r requirements.txt`
2. `python main.py`
3. Jadikan bot admin grup (hapus pesan, blokir user, sematkan pesan).

## Status

- Belum diuji di grup Telegram asli.

## Poin 3: Gabung ZIP

- Semua file digabung menjadi `bot-telegram-grup.zip`.
- Untuk lanjut di akun lain cukup unggah ZIP ini. ZIP berisi token di `bot.py`, jadi jangan dibagikan ke orang lain.

## Poin 4: Kode dipisah per file

- Struktur: `main.py`, `app/config.py`, `app/database.py`, `app/utils.py`, `app/handlers/` (satu file per fitur).
- Token dan ID owner dipindah ke `.env`; contoh di `.env.example`; `.gitignore` mencegah `.env` ikut ter-upload ke Git.
- `bot.py` tidak dipakai lagi. ZIP berisi `.env`, jadi jangan dibagikan.

## Poin 5: Cara menjalankan di Termux

1. `pkg update && pkg upgrade -y`
2. `pkg install python unzip nano -y`
3. `termux-setup-storage`
4. `cp ~/storage/downloads/bot-telegram-grup.zip ~ && cd ~ && unzip bot-telegram-grup.zip`
5. `cd bot-telegram-grup && pip install -r requirements.txt`
6. `nano .env` (isi token baru)
7. `termux-wake-lock && python main.py`

## Poin 6: Error di Termux

- `cp: cannot stat ... bot-telegram-grup.zip`: ZIP tidak ada di folder Download (belum diunduh, beda nama, atau beda folder). Update paket sudah berhasil.
- Solusi: cari file dengan `find /sdcard -name 'bot-telegram-grup*.zip'`, lalu ekstrak. Menunggu hasil dari pengguna.

## Poin 7: Teks contoh dirapikan

- Panduan terpusat di `app/panduan.py`: keterangan + contoh per perintah, bisa disalin sekali ketuk.
- Dipakai di menu dan pesan "CARA PAKAI".

## Poin 8: Menu dan update otomatis

- `/start` = Beranda (tombol Menu). `/menu` = semua perintah sekaligus (tombol Beranda).
- `run.sh`: cek GitHub tiap 60 detik, pasang update, nyalakan ulang bot. `.env` dan `data.json` tidak ikut Git.
- Repo GitHub disarankan private. Jalankan dengan `bash run.sh`.

## Poin 9: Repo publik

- Ditambah `README.md`; `.gitignore` mengecualikan `.env`, `data.json`, `point.md`, ZIP.
- Aktifkan 2FA GitHub karena update terpasang otomatis.

## Poin 10: Pasang lewat git clone

- Setelah kode ada di GitHub: `git clone https://github.com/USERNAME/REPO.git`, salin `.env`, lalu `bash run.sh`.

## Poin 11: Makefile

- `make run` menjalankan bot (dengan update otomatis), `make update` update manual, `make install` pasang library.
- Butuh `pkg install make`. Kode baru harus di-push ke GitHub.

## Poin 12: Tombol menu

- Tombol kategori (Keamanan, Grup, Moderasi, Alat) tetap ada, ditambah Semua Menu dan Beranda.

## Poin 13: Balas pesan pelanggar

- Bot membalas pesan link/promosi/spam, lalu menghapusnya setelah 5 detik (`JEDA_HAPUS` di `app/config.py`).

## Poin 14: Gaya balasan seperti screenshot

- Semua perintah membalas pesan yang dituju; `/pin` menampilkan "PESAN DISEMATKAN".
- Teguran pelanggaran memuat kotak kutipan yang disensor, karena kutipan asli Telegram hilang saat pesan dihapus.

## Poin 15: Target moderasi

- Ban/unban/kick/mute/unmute/resetwarn: balas pesan, `@username`, atau ID. Bisa juga balas teguran bot.
- Username hanya dikenali jika member pernah terlihat oleh bot (batasan Telegram).

## Poin 16: Format jadwal

- `/jadwal 07:00 - 23:00` (tanpa tanda - tetap bisa).

## Poin 17: Jadwal tidak berfungsi

- Bug: "Chat not modified" dianggap gagal sehingga tidak ada pesan. Sudah diperbaiki.
- `/jadwal` kini langsung diterapkan, cek izin bot, dan melaporkan kegagalan ke grup.
- Menunggu hasil tes pengguna (kalau masih gagal: kirim screenshot grup dan log Termux).

## Poin 18: Bahasa resmi dan zona waktu

- Teks yang terlihat member dibuat formal.
- Label zona mengikuti `TIMEZONE`. Dari screenshot, jam HP 1 jam di depan WIB, jadi kemungkinan perlu `Asia/Makassar` (WITA).

## Poin 19: Zona waktu

- Diputuskan memakai WIB: `TIMEZONE=Asia/Jakarta` di `.env`. Tidak perlu ubah kode.

## Poin 20: ZIP final

- Satu ZIP berisi seluruh proyek terbaru (jadwal WIB). Berisi `.env` (rahasia), jangan dibagikan.
- Belum ada konfirmasi pengguna bahwa jadwal sudah berjalan di grup asli.

## Poin 21: Catatan

- Keluhan: yang terbaca hanya kalimat depan. Isi kini disimpan utuh dan ditampilkan saat disimpan serta di `/catatan`.
- Judul banyak kata pakai `|`; bisa juga balas pesan dengan `/simpan judul`.

## Poin 22: Fitur hapus pesan

- Permintaan: hapus pesan, hapus pesan yang dibalas, dan hapus semua; tampilan sangat profesional.
- `/hapus` atau `/del` (balas pesan): hapus pesan itu (album ikut) beserta perintahnya.
- `/hapus 20`: hapus 20 pesan terakhir (maksimal 1000).
- `/purge` (balas pesan): hapus dari pesan itu sampai terbaru.
- `/hapususer` (balas / @username / ID): hapus pesan satu anggota.
- `/hapussemua`: tombol konfirmasi 60 detik, hanya bisa ditekan owner yang meminta. Sematan terbaru tidak dihapus.
- Khusus owner. Laporan hasil terhapus sendiri setelah 5 detik. Tombol menu baru: Hapus Pesan.
- Batas Telegram: hanya pesan kurang dari 48 jam; bot harus admin dengan izin Hapus pesan.
- File baru: `app/riwayat.py` (catatan ID pesan, tanpa isi, di `riwayat.json`) dan `app/handlers/hapus.py`.
- Status: diuji dengan simulasi, belum diuji di grup Telegram asli.

## Poin 23: /del dihapus

- Permintaan: "hapus saja /del". Alias `/del` dihilangkan; perintah hapus pesan hanya `/hapus`.
- Ini menggantikan penyebutan `/del` di Poin 22.

## Poin 24: /buka tidak bisa membuka grup (1 Januari 2027)

- Keluhan: saat `/buka`, grup tidak terbuka; minta dibuat sangat profesional.
- Pemulihan izin kini tahan terhadap jenis izin baru Telegram yang belum dikenal library (sebelumnya bisa error tanpa pesan).
- Pesan penutupan diberi tombol "Buka Grup (Owner)", karena saat grup tertutup owner non-admin tidak bisa mengetik.
- Admin anonim kini mendapat penjelasan (sebelumnya bot diam).
- Bot memeriksa grup benar-benar terbuka; semua kegagalan dilaporkan di grup.
- Bug lain diperbaiki: error pada hapus otomatis pesan pelanggar (`moderasi.py`).
- Status: diuji dengan simulasi, belum diuji di grup Telegram asli. Penyebab pasti belum terkonfirmasi (belum ada log Termux).

## Poin 25: Hapus semua dan teks sambutan

- Permintaan: saat `/hapussemua`, grup jangan ikut terhapus; teks sapa member baru lebih profesional.
- Kode bot tidak punya perintah menghapus grup. Dugaan: semua pesan habis sehingga grup tampak hilang dari daftar chat.
- Kini laporan pembersihan dikirim sebagai pesan baru dan tidak dihapus; pesan awal grup (ID 1) dilewati.
- Sambutan baru: nama, username, tanggal bergabung, urutan anggota, tata tertib sesuai fitur aktif, jam operasional.
- Status: diuji dengan simulasi, belum diuji di grup asli.

## Poin 26: /hapussemua untuk pesan yang sudah berjam-jam

- Permintaan: pesan yang sudah berjam-jam tetap harus terhapus.
- `/hapussemua` kini mencoba semua pesan (hingga 20.000 terbaru), termasuk yang dikirim saat bot mati; tidak berhenti di kegagalan pertama.
- Sematan terbaru tetap disimpan.
- Batas Telegram: dokumentasi menyebut 48 jam, tetapi juga menyebut bot admin dengan izin hapus dapat menghapus pesan apa pun di supergrup. Pesan lebih dari 48 jam perlu dites di grup asli.
- Status: diuji dengan simulasi, belum diuji di grup asli.

## Poin 27: Semua teks dibuat sangat profesional dan rapi

- Permintaan (dengan screenshot popup "Akses ditolak."): teks sangat profesional dan rapi.
- Popup kini: "AKSES TERBATAS - tombol ini hanya untuk pengelola bot".
- Menu, panduan, status, teguran, dan notifikasi dirapikan dengan bahasa baku.
- Popup muncul karena akun penekan tombol tidak ada di `OWNER_IDS`.

## Poin 28: Dukungan channel Telegram

- Permintaan: bot berfungsi di channel, sangat profesional.
- Dikendalikan lewat chat pribadi bot (posting channel tidak memuat identitas penulis).
- Perintah: /channel, /tambahchannel, /lepaschannel, /post, /postpin, /unpinchannel, /hapuspost, /hapussemuapost.
- Sambutan dan pencatatan anggota dimatikan untuk channel.
- Komentar channel dimoderasi lewat grup diskusi (bot admin di grup itu).
- File baru: app/handlers/channel.py; data di channel.json.
- Status: diuji dengan simulasi, belum diuji di channel asli.

## Poin 29: Tombol menu bisa dipakai dan status grup dirapikan

- Permintaan: semua menu di kategori bisa dipakai; teks status lebih profesional dan rapi.
- Tiap kategori punya tombol per perintah: langsung jalan, on/off, atau bot meminta isian (balas pesannya).
- /pin dan /purge tetap harus membalas pesan tujuan.
- Status grup: nama, jumlah anggota, kondisi terbuka/tertutup, perlindungan, layanan.
- Status: diuji dengan simulasi, belum diuji di grup asli.

## Poin 30: Error "Message is not modified"

- Screenshot: pesan GAGAL saat memilih channel yang sudah aktif.
- Diperbaiki: kini muncul notifikasi "Channel ini sudah aktif"; tekan ganda diabaikan.
- Label tombol yang terpotong dipendekkan.
- Status: diuji dengan simulasi, belum dikonfirmasi di Telegram asli.

## Poin 31: Fitur yang bisa dipakai di channel (1 Januari 2027)

- Dikendalikan owner lewat chat pribadi bot, bukan diketik di channel.
- Perintah: /channel, /tambahchannel, /lepaschannel, /post, /postpin, /unpinchannel, /hapuspost, /hapussemuapost.
- Tidak berlaku di channel: sambutan, anti link/promosi/spam, ban/kick/mute, jadwal buka/tutup, catatan. Komentar dimoderasi lewat grup diskusi.
- Dicek dari kode, belum diuji di channel asli. Kode tidak diubah.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 32: Fitur lanjutan channel (1 Januari 2027)

- Permintaan: tambah fitur channel, sangat profesional.
- Baru: /jadwalpost, /antrian, /batalpost, /editpost, /polling, /tandatangan, /infochannel, tombol tautan (`tombol: Label - https://...`). Ada juga di menu Channel.
- /post kini mempertahankan format teks dari pesan yang dibalas dan menampilkan nomor posting.
- File baru: app/handlers/channel_pro.py. Diubah: channel.py, menu.py, panduan.py, main.py, README.md.
- Jadwal terlambat lebih dari 1 jam tidak dikirim, owner diberi tahu.
- Status: diuji dengan simulasi (library Telegram tiruan), belum diuji di Telegram asli.

## Poin 33: Sapaan pelanggan baru di channel (1 Januari 2027)

- Permintaan: sapa tiap ada yang join channel, sangat profesional.
- Bawaan aktif; matikan dengan /sambutchannel off (ada juga di menu Channel).
- Yang bergabung dalam 10 detik disapa sekaligus; pesan senyap; sapaan lama dihapus.
- Syarat: bot admin channel dan channel terdaftar (/tambahchannel). Nama pelanggan baru terlihat publik di channel.
- /hapuspost bisa ikut menghitung pesan sapaan sebagai posting terakhir.
- Status: diuji dengan simulasi, belum diuji di channel asli.

## Poin 34: Balas langsung isi tanpa perintah (1 Januari 2027)

- Permintaan: cukup balas pesan bot lalu ketik isinya, tanpa /jadwalpost; hanya balasan atas pesan itu yang diproses; sangat profesional.
- Format salah: bot menampilkan "Format belum sesuai" dan bertanya ulang, tanpa menyuruh mengetik perintah. Berlaku untuk semua menu isian.
- Pertanyaan tidak hangus bila gagal, tersimpan di isian.json (tetap berlaku setelah restart), dan hanya bisa dipakai sekali setelah berhasil.
- Jam boleh ditulis 20:00 atau 20.00. Petunjuk "Jadwalkan" diperjelas, kolom ketik diberi contoh.
- Pertanyaan yang dikirim sebelum pembaruan tidak berlaku; tekan tombolnya lagi.
- Diubah: menu.py, utils.py, channel.py, channel_pro.py, .gitignore.
- Status: diuji dengan simulasi (library Telegram tiruan), belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 35: Semua fitur "balas pesan ini" (1 Januari 2027)

- Permintaan: semua fitur yang meminta balasan harus berfungsi, sangat profesional; kode lain tidak diganti/dihapus.
- 26 isian diuji lewat alur balasan (simulasi).
- Fitur khusus grup atau khusus chat pribadi kini diberi tahu lewat popup sebelum bot bertanya.
- Bila belum berhasil (username tak dikenal, izin kurang, nomor tidak ada, dll.), bot bertanya ulang.
- Jadwal grup menerima 07.00 - 23.00 maupun 07:00 - 23:00.
- /pin dan /purge tidak diubah: tetap membalas pesan tujuan.
- Status: belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 36: Apakah fitur hanya berfungsi lewat balasan? (1 Januari 2027)

- Tidak. Perintah lama (mis. /jadwalpost 20:00 Selamat malam) dan tombol menu tetap berfungsi.
- Isian tanpa perintah hanya diproses bila membalas pesan "balas pesan ini"; pesan biasa tidak memicu fitur isian.
- Kalkulator "=" tetap seperti semula. Kode tidak diubah pada poin ini.

## Poin 37: Balas pesan dinonaktifkan di grup (1 Januari 2027)

- Permintaan: di grup jangan ada "balas pesan ini" karena terlihat member dan membuat penuh.
- Di grup, tombol isian kini memunculkan popup (hanya terlihat owner) berisi contoh perintah; bot tidak mengirim pesan.
- Pertanyaan lama di grup tidak diproses lagi. Chat pribadi tetap seperti semula.
- Tombol langsung (status, buka/tutup, saklar) dan perintah ketik tidak berubah.
- Status: diuji dengan simulasi, belum diuji di Telegram asli.

## Poin 38: Pesan dobel saat tombol ditekan sekali (1 Januari 2027)

- Permintaan: semua menu/tombol tidak boleh dobel, sangat profesional.
- Dugaan penyebab: ketukan kedua terproses sebelum tombol berubah, atau bot berjalan di dua sesi (belum dipastikan).
- Semua tombol dan perintah ketik yang sama diabaikan bila diulang dalam 2 detik.
- Saklar (Anti Tautan/Promosi/Spam, Sambutan) di grup: hanya popup dan warna tombol berubah, tanpa pesan baru.
- Bot menolak berjalan dua kali di perangkat yang sama.
- File baru: app/antiganda.py. Diubah: main.py, utils.py, menu.py, .gitignore.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 39: Nama tombol menu terpotong (1 Januari 2027)

- Permintaan: nama tombol tidak boleh terpotong, sangat profesional.
- Nama pendek tetap dua kolom; nama lebih dari 13 huruf kini satu baris penuh (berlaku di semua kategori).
- Nama dan fungsi tombol tidak diubah; hanya susunannya. Diubah: app/handlers/menu.py.
- Status: belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 40: Semua nama kategori tidak boleh tertutup (1 Januari 2027)

- Permintaan: semua nama kategori/tombol terbaca penuh, sangat profesional.
- Menu utama dan semua halaman kategori kini satu tombol per baris (menggantikan susunan Poin 39).
- Pengecualian: pasangan saklar 🟢/🔴 di chat pribadi tetap berdampingan (nama pendek).
- Diubah: app/handlers/menu.py. Status: belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 41: Kendali grup dari chat pribadi (1 Januari 2027)

- Permintaan: grup bisa dikelola dari chat pribadi seperti channel, sangat profesional.
- Baru: /grup atau tombol "Pilih Grup"; perintah grup di chat pribadi berlaku untuk grup bertanda centang.
- /pin, /purge, /hapussemua tetap dijalankan di grup.
- /hapus <jumlah> dan /hapususer mengirim tanda sementara di grup, dan laporannya muncul sebentar di grup.
- Catatan (/simpan dll.) di chat pribadi kini mengikuti grup aktif.
- File baru: app/jarak.py, app/handlers/grup.py. Diubah: utils.py, menu.py, catatan.py, pengguna.py, main.py, .gitignore.
- Status: diuji simulasi sebagian, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 42: Anti culik member dan anti promosi diperkuat (1 Januari 2027)

- Permintaan: member tidak bisa diculik, anti promosi diperkuat, sangat profesional.
- Baru: Anti Culik (/anticulik on|off, bawaan aktif): hapus notifikasi masuk/keluar, blokir bot yang dimasukkan anggota biasa, username tidak dipajang di sambutan.
- Anti promosi: kenali ajakan (cek bio, minat dm, open order, join grup), huruf mirip, dan huruf diulang.
- Batas: bot tidak bisa mencegah culik sepenuhnya. "Sembunyikan Anggota" Telegram baru tersedia untuk grup 100+ anggota.
- File baru: app/handlers/anticulik.py. Status: diuji simulasi sebagian, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 43: Anti promosi tersamar (1 Januari 2027)

- Permintaan: anti promosi diperketat sekali, karena promosi biasanya disamarkan.
- Dikenali: huruf hias/emoji/mirip, angka pengganti huruf, kata dipecah simbol atau spasi, link "titik com", nomor ditulis dengan kata atau dipisah, akhiran an/nya/in, dan nama akun berisi link/ajakan.
- Batas: tidak bisa 100%. Tulisan di dalam gambar/video/suara dan istilah baru tidak terbaca; tambahkan istilah lewat /tambahkata.
- File baru: app/samaran.py. Diubah: moderasi.py. Status: diuji dengan contoh, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 44: Susunan tombol kembali seperti semula (1 Januari 2027)

- Permintaan: kategori dibuat sama persis seperti sebelumnya.
- Menu utama dan kategori kembali dua kolom (membatalkan Poin 39 dan 40); sebagian nama panjang bisa terpotong lagi di layar sempit.
- Tombol "Pilih Grup" (baris paling bawah menu utama) dan "Anti Culik" tetap ada.
- Diubah: app/handlers/menu.py. Status: belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 45: Satu tombol on/off (1 Januari 2027)

- Permintaan: tekan sekali aktif (hijau), tekan lagi nonaktif; jangan dua tombol; berlaku di semua.
- Anti Tautan, Promosi, Spam, Culik, Sambutan (chat pribadi dan grup) serta Sapaan Channel kini satu tombol.
- Di chat pribadi mengikuti grup/channel aktif; bila grup belum dipilih tombol bertanda putih.
- Diubah: menu.py, antiganda.py. Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 46: Anti Culik dihapus (1 Januari 2027)

- Permintaan: hapus anti culik.
- Dihapus: app/handlers/anticulik.py, perintah /anticulik, tombol, status, dan panduannya.
- Username kembali tampil di sambutan. Notifikasi masuk/keluar dan bot yang dimasukkan anggota tidak lagi ditangani.
- Anti promosi (Poin 42-43) tetap aktif.
- Diubah: main.py, keamanan.py, menu.py, sambutan.py, database.py, panduan.py.
- Status: dicek kompilasi, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 47: Hapus grup dari daftar (1 Januari 2027)

- Permintaan: grup bisa dihapus, sangat profesional.
- Baru: /grup -> "Hapus Grup" -> pilih grup -> konfirmasi: "Hapus dari Daftar" (bot tetap di grup) atau "Keluarkan Bot" (bot keluar, pengaturan grup dihapus).
- Grup bernama sama diberi 4 angka terakhir ID.
- Memunculkan lagi: kirim /grup di grup itu, atau masukkan ulang bot.
- Batas: grup Telegram-nya sendiri tidak bisa dihapus lewat bot.
- Diubah: app/jarak.py, app/handlers/grup.py, app/handlers/channel.py.
- Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 48: Menu grup disederhanakan, grup terpilih otomatis (1 Januari 2027)

- Permintaan: Channel dan Pilih Grup hanya di chat pribadi; grup otomatis terpilih saat bot dimasukkan.
- Menu di grup: tanpa Channel dan Pilih Grup (termasuk di "Semua Menu"). Perintah di grup berlaku untuk grup itu.
- Chat pribadi: menu lengkap, semua grup terlihat.
- Owner memasukkan bot ke grup: grup itu langsung bertanda centang. Orang lain yang memasukkan: hanya masuk daftar.
- Diubah: menu.py, channel.py, jarak.py.
- Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 49: Tidak ada centang otomatis (1 Januari 2027)

- Permintaan: grup jangan tercentang otomatis (membatalkan bagian centang otomatis Poin 48).
- Centang hanya muncul setelah owner menekan grup di "Pilih Grup", walaupun grupnya cuma satu.
- Pilihan yang sudah tersimpan sebelumnya tetap berlaku sampai diganti.
- Bila belum memilih, perintah grup di chat pribadi meminta pilih grup dulu.
- Diubah: app/jarak.py, app/handlers/channel.py.
- Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 50: Balas pesan lewat Salin Tautan (1 Januari 2027)

- Permintaan: bisa membalas pesan memakai "Salin Tautan", hanya di chat pribadi, sangat profesional, tanpa menghapus kode.
- Cara 1: tempel tautan -> bot bertanya -> balas pertanyaan dengan teks atau media.
- Cara 2: `tautan isi balasan`, atau foto/video dengan keterangan diawali tautan (langsung terkirim).
- Cara 3: `/balas tautan`, atau menu "Balas via Tautan".
- Mendukung grup publik/privat, topik forum, posting channel, dan komentar channel. Format teks dipertahankan.
- Tanda tangan channel ikut ditambahkan pada balasan di channel.
- Syarat: owner saja; bot anggota grup; channel harus terdaftar. Pesan diteruskan (forward) tidak diproses.
- Batas: satu media per balasan (album tidak utuh); grup tanpa opsi Salin Tautan tidak bisa.
- File baru: app/handlers/balas.py. Diubah: main.py, menu.py, panduan.py, README.md, .gitignore.
- Status: diuji dengan simulasi (21 pemeriksaan lulus), belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 51: Error InvalidToken di Termux (1 Januari 2027)

- Screenshot: `telegram.error.InvalidToken`, token yang terbaca masih `isi_token_dari_botfather` (contoh).
- Penyebab: `.env` di folder `~/Bot-Telegram` belum diisi token asli. Bukan karena fitur baru.
- Solusi: `cd ~/Bot-Telegram`, `nano .env`, isi `BOT_TOKEN` dari @BotFather dan `OWNER_IDS`, simpan, lalu `make run`.
- Jangan kirim atau screenshot isi token.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 52: Token dan ID tetap dipertahankan (1 Januari 2027)

- Permintaan: token dan ID jangan dihapus, sama seperti ZIP 25.
- Dicek: `.env` di ZIP terbaru sama persis dengan ZIP 25.
- `.env` tidak ikut GitHub (`.gitignore`), jadi folder hasil `git clone` harus disalin `.env`-nya dari ZIP.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 53: Grup tidak terdeteksi, balas tautan khusus grup (1 Januari 2027)

- Masalah: bot sudah admin, tetapi /grup menampilkan "Belum ada grup".
- Penyebab belum pasti. Kemungkinan: belum ada kejadian dari grup yang diterima bot, grup pernah dihapus lewat "Hapus Grup", atau bot yang sama berjalan di perangkat lain.
- Baru: tombol "Daftarkan lewat Tautan" (/tambahgrup) dan "Tambahkan Bot ke Grup". /menu di grup oleh owner juga mendaftarkan grup.
- Balas via Tautan sekarang hanya untuk pesan grup (posting channel ditolak; komentar di grup diskusi tetap bisa).
- Diubah: app/jarak.py, app/handlers/grup.py, app/handlers/menu.py, app/handlers/balas.py, app/panduan.py, main.py, README.md.
- Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 54: Blokir otomatis saat member keluar (2 Januari 2027)

- Permintaan: member yang keluar dari channel atau grup langsung diblokir agar tidak bisa masuk lagi, ada on/off, sangat profesional.
- Menu baru "Blokir Saat Keluar": tombol on/off grup dan channel, daftar terblokir, buka blokir.
- Perintah: /blokirkeluar on|off, /blokirchannel on|off, /terblokir.
- Bawaan nonaktif. Admin, owner, bot, dan member yang dikeluarkan admin tidak ikut diproses.
- Owner mendapat laporan tiap pemblokiran beserta tombol Buka Blokir.
- Syarat: bot admin dengan izin blokir anggota; grup harus supergroup. Yang sudah keluar sebelumnya tidak terkena.
- File baru: app/handlers/blokir.py (data: blokir.json). Diubah: main.py, menu.py, panduan.py, keamanan.py, README.md, .gitignore.
- Status: diuji dengan tiruan library Telegram (21 pemeriksaan lulus), belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 55: Notifikasi blokir dan menu per grup/channel (2 Januari 2027)

- Permintaan: notifikasi seperti di foto, sangat profesional; di grup/channel menu otomatis sesuai tempatnya; di chat pribadi wajib pilih grup atau channel.
- Notifikasi "[Notification] | @bot, Terdeteksi seseorang keluar ... telah berhasil diblokir" dikirim ke grup/channel, terhapus dalam 10 detik, bisa on/off.
- Chat pribadi: menu Blokir Saat Keluar selalu menampilkan daftar grup dan channel untuk dipilih. Channel tidak lagi terpilih otomatis walau cuma satu.
- Grup: /menu langsung untuk grup itu. Channel: kirim /menu, panel khusus owner, hilang setelah 2 menit.
- Daftar terblokir dari grup/channel dikirim ke chat pribadi owner.
- Posting dan fitur channel lain tetap lewat chat pribadi.
- Diubah: blokir.py, channel.py, main.py, README.md.
- Status: diuji dengan tiruan library Telegram, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 56: Teks notifikasi blokir lebih profesional (2 Januari 2027)

- Permintaan: teks notifikasi keluar grup/channel dibuat sangat profesional.
- Judul "NOTIFIKASI KEAMANAN | @bot", berisi nama, username, waktu WIB, status, dan penjelasan resmi. Kata menyesuaikan grup (anggota) atau channel (pelanggan).
- Tetap terhapus dalam 10 detik. ID akun tidak ditampilkan di grup/channel.
- Diubah: app/handlers/blokir.py.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 57: Pelanggaran langsung dihapus (2 Januari 2027)

- Permintaan (dengan screenshot): kalimat "akan dihapus dalam 5 detik" dibuang; spam, promosi, dan link langsung dihapus lalu diberi peringatan.
- Menggantikan jeda 5 detik di Poin 13. Pesan dihapus dulu, lalu peringatan dikirim. Kotak kutipan tersensor tetap ada.
- Hukuman tidak berubah (3 peringatan = bisu 60 menit; spam = bisu 10 menit).
- Diubah: app/handlers/moderasi.py, app/config.py.
- Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 58: Tombol menu dirapikan (2 Januari 2027)

- Permintaan (dengan screenshot): semua kategori dibuat sangat rapi dan profesional.
- Menu utama dua kolom. Chat pribadi 5 baris seimbang; grup 3 baris berpasangan + "Semua Menu".
- Label dipersingkat: "Anti Keluar" (dulu Blokir Saat Keluar), "Balas Tautan".
- Tombol tiap kategori dipasangkan sejenis (Buka/Tutup, Blokir/Buka Blokir, dll). Panel Anti Keluar juga dua kolom.
- Perlu kirim /menu lagi; pesan menu lama tidak berubah sendiri.
- Diubah: app/handlers/menu.py, app/handlers/blokir.py.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 59: Foto preview menu (2 Januari 2027)

- Permintaan: foto preview menu.
- Dibuat preview-menu.png dari susunan tombol di kode (ilustrasi, tanpa emoji; bukan screenshot Telegram).
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 60: Emoji tiap menu (2 Januari 2027)

- Permintaan: tiap kategori diberi emoji, sangat profesional.
- Setiap perintah punya ikon di halaman kategori, Semua Menu, dan tombol on/off. Ikon ganda dibedakan (Lepas Semua, Antrian).
- Perbaikan bug lama: panduan /tambahgrup salah tempat di KATEGORI (dipindah ke PANDUAN).
- Diubah: panduan.py, utils.py, menu.py, blokir.py.
- Status: diuji simulasi, belum di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 61: Isi kutipan pelanggar disembunyikan (2 Januari 2027)

- Permintaan (dengan screenshot): pesan yang dikutip di peringatan diganti ****, sangat profesional, di semua peringatan.
- Seluruh isi pesan diganti "********" dan keterangan resmi. Nama pengirim tetap tampil.
- Berlaku untuk peringatan pelanggaran, spam, dan pengirim atas nama channel.
- Temuan: pertanyaan "ngajak anggota baru gabung ke grup" terdeteksi sebagai "Ajakan promosi" (kemungkinan salah deteksi). Filter belum diubah.
- Diubah: app/handlers/moderasi.py.
- Status: belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 62: Koreksi kutipan (2 Januari 2027)

- Permintaan: teks peringatan tetap seperti semula, hanya isi pesan yang dibalas diganti bintang.
- Menggantikan Poin 61: kalimat keterangan tambahan di kotak kutipan dihapus. Kotak berisi nama pengirim dan "*****".
- Diubah: app/handlers/moderasi.py.
- Status: belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 63: Fitur Daget (2 Januari 2027)

- Permintaan: tambah fitur daget, menu hanya di chat pribadi, sangat profesional.
- Tafsiran (belum dikonfirmasi): daget = DANA Kaget. Link dibuat sendiri di aplikasi DANA; bot hanya membagikannya. Bot tidak menyimpan atau membuat saldo.
- Menu: tombol "Daget" atau /daget di chat pribadi; link DANA Kaget juga bisa langsung ditempel.
- Alur: draf -> pilih grup/channel (bisa banyak) -> pesan pengantar, sematkan -> Kirim Sekarang atau Jadwalkan.
- Kartu di grup/channel: tombol "Klaim DANA Kaget", batas waktu, peringatan jangan bagikan PIN/OTP.
- Kelola: Tandai Habis, Tarik dari Semua Tujuan, otomatis berakhir 24 jam sejak draf dibuat.
- Keamanan: hanya owner; hanya link resmi https://link.dana.id/...kaget; link disamarkan di rincian; /daget di grup langsung dihapus.
- Batas: bot tidak bisa tahu kuota sudah habis (tandai manual); siapa pun yang melihat kartu bisa meneruskan link.
- File baru: app/handlers/daget.py (data: daget.json). Diubah: main.py, menu.py, panduan.py, README.md, .gitignore.
- Status: diuji dengan tiruan library Telegram (26 pemeriksaan lulus), belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 64: Daget ke grup dan saluran (2 Januari 2027)

- Permintaan: daget bisa dikirim ke grup dan saluran, sangat profesional.
- Sudah didukung sejak Poin 63; kini tampilannya dipisah: bagian GRUP dan SALURAN dengan jumlah terpilih.
- Baru: Pilih/Lepas Semua per jenis, tombol Daftarkan Grup/Saluran bila kosong, Muat Ulang, alasan gagal kirim yang mudah dipahami.
- Syarat saluran: bot admin dengan izin kirim pesan, terdaftar lewat /tambahchannel (sematan butuh izin tambahan).
- Diubah: app/handlers/daget.py, panduan.py, README.md.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 65: Daget grup dan saluran dipisah (2 Januari 2027)

- Permintaan: pisah grup dan saluran.
- Menu Daget: "Daget Grup" dan "Daget Saluran", masing-masing punya buat, daftar, dan daftarkan sendiri.
- Draf hanya menampilkan tujuan sesuai jenisnya. Menggantikan tampilan gabungan di Poin 64.
- Link yang ditempel langsung: bot menanyakan untuk grup atau saluran.
- Link yang sama boleh dipakai satu kali di grup dan satu kali di saluran (kuota tetap satu, dibagi bersama).
- Diubah: app/handlers/daget.py.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 66: Daget gabungan Grup + Saluran (2 Januari 2027)

- Permintaan: bisa buat keduanya, sangat profesional.
- Baru: menu ketiga "Daget Grup + Saluran"; Daget Grup dan Daget Saluran tetap ada.
- Satu draf dikirim ke grup dan saluran sekaligus; wajib pilih minimal satu dari masing-masing.
- Tandai Habis / Tarik berlaku untuk semua tujuan daget itu sekaligus.
- Link yang ditempel langsung: pilihan Grup, Saluran, atau Keduanya.
- Diubah: app/handlers/daget.py.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 67: Hapus daftar daget sekaligus (2 Januari 2027)

- Permintaan: daftar daget bisa dihapus sekaligus tanpa satu per satu, sangat profesional.
- Di Daftar Daget: tombol "Pilih & Hapus" (centang, Pilih Semua, 8 per halaman) dan "Hapus Semua".
- Di Pusat Daget: tombol "Bersihkan Daftar Daget" untuk semua jenis, termasuk draf yang belum dipilih jenisnya.
- Selalu ada konfirmasi berisi jumlah per status. Daget yang masih tayang dilindungi (tandai habis/tarik dulu).
- Daget terjadwal yang ikut dihapus batal dikirim. Pesan yang sudah ada di grup/saluran tidak diubah.
- File baru: app/handlers/daget_hapus.py. Diubah: daget.py, main.py, README.md.
- Status: diuji dengan tiruan library Telegram (18 pemeriksaan lulus), belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 68: Hapus baris "Batas" dan tanda WIB (2 Januari 2027)

- Permintaan: "batas hapus saja", teks sangat profesional, semua jam diberi tanda WIB.
- Tafsiran (belum dikonfirmasi): yang dihapus baris "Batas" di rincian daget. Kartu di grup/saluran tetap memuat "Berlaku paling lambat", dan daget tetap berakhir otomatis 24 jam.
- WIB kini tampil di daftar daget, antrian posting, daftar terblokir, panduan, contoh, dan pertanyaan isian jadwal.
- Isian jam boleh memakai akhiran WIB (mis. 20:00 WIB), boleh juga tanpa.
- Label zona mengikuti TIMEZONE di .env (Asia/Jakarta = WIB).
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 69: Tanda WIB di menu isian jam (2 Januari 2027)

- Permintaan: menu yang mengisi jam diberi tanda WIB, sangat profesional.
- Tombol menjadi "Jadwal WIB" (grup), "Jadwalkan WIB" (channel dan daget); judul pertanyaan dan panduannya ikut memuat WIB.
- Perlu kirim /menu lagi; pesan menu lama tidak berubah sendiri.
- Diubah: menu.py, daget.py, panduan.py.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 70: Hapus fitur penyebutan username (2 Januari 2027)

- Permintaan: fitur penyebutan username dihapus, sangat profesional.
- Tafsiran (belum dikonfirmasi): yang dihapus aturan Anti Promosi "Penyebutan username". Pesan berisi @username tidak lagi dihapus atau diberi peringatan hanya karena mention.
- Tetap aktif: anti tautan, pesan terusan, nomor telepon, kontak/story, via bot, ajakan dan kata promosi.
- Tidak diubah: baris Username di sambutan dan notifikasi keamanan, serta perintah /ban @username dan sejenisnya.
- Diubah: app/handlers/moderasi.py.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 71: Hapus aturan pembagian nomor telepon (2 Januari 2027)

- Permintaan: hapus saja pembagian nomor telepon, sangat profesional.
- Tafsiran (belum dikonfirmasi): yang dihapus aturan Anti Promosi "Pembagian nomor telepon". Pesan berisi nomor telepon tidak lagi dihapus atau diberi peringatan hanya karena nomornya.
- Tetap aktif: anti tautan (termasuk wa.me), pesan terusan, kontak/story, via bot/tombol, ajakan dan kata promosi, nama akun berisi promosi, anti spam.
- Diubah: app/handlers/moderasi.py, app/samaran.py.
- Status: diuji dengan pesan tiruan, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 72: Cek ulang penyebutan username (2 Januari 2027)

- Permintaan: hapus juga penyebutan username, sangat profesional.
- Hasil cek: aturan "Penyebutan username" sudah tidak ada sejak Poin 70. Uji pesan tiruan "@budi123" dan "halo @toko_maju apa kabar" lolos. Kode tidak diubah.
- Bila bot masih menegur karena username: kemungkinan masih menjalankan versi lama (make run mengambil versi dari GitHub).
- Belum dikonfirmasi: apakah yang dimaksud nama pelanggar di pesan peringatan atau baris Username di sambutan.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 73: Hapus total kategori Keamanan (2 Januari 2027)

- Permintaan: kategori keamanan dihapus total, sangat profesional.
- Dihapus: tombol Keamanan, /antilink, /antipromo, /antispam, /tambahkata, /hapuskata, /daftarkata, /status, beserta mesin penghapus pesan otomatis dan peringatannya.
- Ikut dihapus: /resetwarn (tidak ada lagi peringatan yang bisa direset). Tata tertib sambutan tinggal aturan sopan santun.
- Tetap ada: ban/mute/kick, hapus pesan manual, Blokir Saat Keluar, sambutan, jadwal, channel, daget, kalkulator.
- File dihapus: app/handlers/keamanan.py, app/handlers/moderasi.py, app/samaran.py.
- Tombol menu lama yang sudah dihapus menjawab "Fitur ini sudah tidak tersedia".
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 74: Sertakan file .env di ZIP (2 Januari 2027)

- Permintaan: file .env dimasukkan, sangat profesional.
- File .env asli disalin apa adanya ke ZIP proyek (isi tidak diubah, tidak ditulis di catatan ini).
- .env tetap tercantum di .gitignore, jadi tidak ikut terunggah lewat git.
- ZIP ini memuat token bot: jangan dibagikan. Bila sempat terbagi, ganti token lewat @BotFather.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 75: Susunan kategori menu utama (2 Januari 2027)

- Permintaan (dengan screenshot): kategori disesuaikan, mis. Grup berdampingan dengan Channel, sangat profesional.
- Chat pribadi: Grup | Channel, Moderasi | Hapus Pesan, Anti Keluar | Balas Tautan, Daget | Alat, Pilih Grup | Semua Menu.
- Di grup: Grup | Moderasi, Hapus Pesan | Anti Keluar, Alat | Semua Menu.
- Ikon Grup menjadi 👥, Pilih Grup menjadi 🎯. Urutan "Semua Menu" mengikuti susunan baru.
- Perlu memulai ulang bot lalu kirim /menu; pesan menu lama tidak berubah sendiri.
- Diubah: app/handlers/menu.py, app/panduan.py.
- Status: diperiksa sintaksnya, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 76: Pilih Grup masuk kategori Grup (2 Januari 2027)

- Permintaan (dengan screenshot): Pilih Grup ditaruh di dalam kategori Grup seperti Channel, sangat profesional.
- Tombol Pilih Grup dihapus dari menu utama; "Semua Menu" menjadi satu baris penuh.
- Kategori Grup (chat pribadi): baris pertama "Pilih Grup" | "Daftarkan Grup", lalu tombol grup lainnya. Di dalam grup kedua tombol tidak tampil.
- Perlu memulai ulang bot lalu kirim /menu.
- Diubah: app/handlers/menu.py, app/panduan.py.
- Status: susunan tombol diuji di luar Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 77: Tanda hijau Sapaan Channel (2 Januari 2027)

- Permintaan (dengan screenshot): saat sapaan aktif diberi tanda hijau, sangat profesional.
- Penyebab menurut kode: tanda hanya muncul bila ada channel yang dipilih; di screenshot kemungkinan belum ada (atau bot masih versi lama).
- Tombol kini selalu bertanda: 🟢 aktif, 🔴 nonaktif, ⚪ channel belum dipilih.
- Menu Channel menampilkan nama channel aktif dan status sapaan di bagian atas.
- Daftar channel diberi tombol "Menu Channel" agar langsung kembali setelah memilih.
- Diubah: app/handlers/menu.py, app/handlers/channel.py.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 78: Grup dan channel terdeteksi otomatis (2 Januari 2027)

- Permintaan: tanpa tambah/pilih grup atau channel, sangat profesional. Grup: https://t.me/disiniadajob, channel: https://t.me/zzhaaaw.
- Menggantikan Poin 49 (dulu tanpa centang otomatis).
- Bot mendeteksi saat dimasukkan/dijadikan admin, saat ada pesan/posting, dan saat mulai (AUTO_CHAT; bawaan dua alamat di atas).
- Yang baru terdeteksi langsung aktif; owner diberi tahu lewat chat pribadi.
- Hanya tempat yang adminnya owner yang dipilih otomatis (grup orang lain tidak).
- Tombol Tambah/Daftarkan hilang bila sudah ada; tombol Pilih muncul hanya bila lebih dari satu. Perintah lama tetap bisa diketik.
- Bot dikeluarkan: otomatis dihapus dari daftar. Yang sengaja dilepas tidak terdeteksi lagi.
- Syarat: bot admin di channel dan grup; owner admin di keduanya.
- File baru: app/otomatis.py. Diubah: main.py, config.py, jarak.py, channel.py, menu.py.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.

## Poin 79: Khusus satu grup dan satu channel (2 Januari 2027)

- Permintaan: hilangkan tambah/pilih grup dan channel; bot hanya untuk 2 tempat itu, sangat profesional.
- Grup @disiniadajob dan channel @zzhaaaw (bisa diubah: TARGET_GRUP, TARGET_CHANNEL di .env). Grup/channel lain diabaikan.
- Dihapus: /grup, /tambahgrup, /channel, /tambahchannel, /lepaschannel, tombol pilih/daftar, Hapus Grup, app/handlers/grup.py.
- Anti Keluar di chat pribadi: grup dan channel dalam satu panel.
- Daget: tujuan terisi otomatis, tanpa centang tujuan.
- Menggantikan AUTO_CHAT dan pemilihan pada Poin 78.
- Username publik jangan diganti tanpa memperbarui pengaturan. Bot harus admin di keduanya.
- Status: diuji dengan tiruan library Telegram, belum diuji di Telegram asli.
- Lanjut di akun lain: unggah ZIP proyek dan point.md terbaru ini.
