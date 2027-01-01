# 🤖 Bot Moderasi Grup Telegram

Bot moderasi grup berbasis Python (`python-telegram-bot`).

## ✨ Fitur

- 👋 Sapaan member baru
- 🛡 Anti link, anti promosi, anti spam
- ⏰ Buka dan tutup grup otomatis sesuai jam
- 📢 Pengumuman dan sematkan pesan
- 🔨 Ban, kick, dan bisukan
- 🧰 Catatan dan kalkulator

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

## 🔄 Update Otomatis

`make run` memeriksa GitHub tiap 60 detik, memasang versi baru, lalu menyalakan ulang bot. `make update` memasang versi baru saat itu juga.

## 🔒 Keamanan

Jangan pernah mengunggah file `.env`.
