# 🤖 Bot Pengelola Grup Telegram

Bot pengelola grup berbasis Python (`python-telegram-bot`).

## ✨ Fitur

- 👋 Sapaan member baru
- ⏰ Buka dan tutup grup otomatis sesuai jam
- 📢 Pengumuman dan sematkan pesan
- 🔨 Ban, kick, dan bisukan
- 🗑 Hapus pesan: satuan, sejumlah, sejak pesan tertentu, per anggota, atau semua
- 🧰 Catatan dan kalkulator
- 🎁 Daget (DANA Kaget) ke grup/saluran, dikelola dari chat pribadi: `/daget` (daftar bisa dihapus sekaligus)

## 🚀 Instalasi (Termux)

```bash
pkg install -y python python-pip git nano make
git clone https://github.com/USERNAME/REPO.git
cd REPO
make install
nano .env
make run
```

## ⚙️ Konfigurasi

| Variabel | Keterangan |
|---|---|
| `BOT_TOKEN` | Token dari @BotFather |
| `OWNER_IDS` | ID Telegram yang boleh memakai perintah, dipisah koma |
| `TIMEZONE` | Zona waktu, bawaan `Asia/Jakarta` |

Jadikan bot admin grup dengan izin hapus pesan, batasi anggota, dan sematkan pesan.

Telegram hanya mengizinkan bot menghapus pesan berumur kurang dari 48 jam. `/hapususer` hanya menjangkau pesan yang terlihat bot sejak fitur ini terpasang.

## 🔄 Update Otomatis

`make run` memeriksa GitHub tiap 60 detik, memasang versi baru, lalu menyalakan ulang bot. `make update` memasang versi baru saat itu juga.

## 🔒 Keamanan

Jangan pernah mengunggah file `.env`.

## 📋 Contoh Perintah

| Perintah | Fungsi |
|---|---|
| `/menu` | Membuka menu |
| `/jadwal 07:00 - 23:00` | Jadwal buka dan tutup grup |
| `/mute @username 10m` | Bisukan anggota (bisa juga ID atau balas pesan) |
| `/hapus` (balas pesan) | Hapus pesan yang dibalas |
| `/hapus 20` | Hapus 20 pesan terakhir |
| `/purge` (balas pesan) | Hapus dari pesan itu sampai terbaru |
| `/hapususer @username` | Hapus pesan satu anggota |
| `/hapussemua` | Hapus semua pesan (dengan konfirmasi) |
| `/pin` | Sematkan pesan yang dibalas |
| `/pengumuman <teks>` | Kirim pengumuman |

## 🛠 Perintah Make

`make install`, `make run`, `make update`

## Channel

1. Jadikan bot admin channel (kirim, edit, dan hapus pesan).
2. Bot terhubung otomatis; tidak perlu menambah atau memilih.
3. `/post`, `/postpin`, `/unpinchannel`, `/hapuspost 5`, `/hapussemuapost`.

Fitur moderasi anggota berlaku di grup, termasuk grup diskusi yang tertaut dengan channel.

### Fitur lanjutan channel

- `/jadwalpost [hari/bulan] jam:menit isi`, `/antrian`, `/batalpost nomor`
- `/editpost nomor teks`, `/polling tanya | a | b`
- `/tandatangan teks|off`, `/infochannel`
- `/sambutchannel on|off`: sapaan pelanggan baru (bawaan aktif, senyap, hanya sapaan terbaru disimpan).
- Tombol tautan: tambahkan baris `tombol: Label - https://alamat` pada isi posting.

Jadwal yang terlewat lebih dari 1 jam (bot mati) tidak dikirim dan dilaporkan ke owner.

## 🚪 Blokir Saat Keluar

Menu **Blokir Saat Keluar** atau `/terblokir`. Bawaan nonaktif.

- Grup: `/blokirkeluar on|off`. Channel (chat pribadi): `/blokirchannel on|off`.
- Hanya yang keluar sendiri; admin, owner, dan bot dikecualikan.
- Bot harus admin dengan izin memblokir anggota. Grup harus supergroup.
- Setiap pemblokiran dilaporkan ke owner (kirim `/start` ke bot), lengkap dengan tombol buka blokir.
- Notifikasi di grup/channel terhapus otomatis setelah 10 detik (bisa on/off).
- Chat pribadi: grup dan channel diatur dalam satu panel. Di grup: `/menu` langsung untuk grup itu. Di channel: kirim `/menu` (panel perlindungan; tombol hanya untuk owner).
- Yang sudah keluar sebelum fitur dinyalakan tidak ikut diblokir.

## 🔗 Khusus Satu Grup dan Satu Channel

Bawaan `@disiniadajob` (grup) dan `@zzhaaaw` (channel); bisa diubah lewat `TARGET_GRUP` dan `TARGET_CHANNEL` di `.env`. Grup dan channel lain diabaikan. Bila username publik diganti, perbarui juga pengaturan ini.

## ↩️ Balas Pesan lewat Salin Tautan (chat pribadi)

1. Di grup, tekan pesan lalu pilih **Salin Tautan**.
2. Tempel di chat pribadi bot. Bot meminta isi balasan; balas pertanyaan itu dengan teks atau media.
3. Cara cepat: `tautan isi balasan`, atau foto/video dengan keterangan diawali tautan.

Hanya untuk grup (bukan posting channel). Bot harus anggota grup tersebut. Grup biasa tanpa fitur "Salin Tautan" tidak dapat dipakai. Satu balasan memuat satu media.
