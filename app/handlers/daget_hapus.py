"""Hapus daftar daget sekaligus: pilih beberapa atau bersihkan semua.

Daget yang masih tayang (atau sedang dikirim) selalu dilindungi, karena tombol
klaimnya masih aktif di grup/saluran dan harus ditutup lebih dulu.
"""
from datetime import datetime

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import TelegramError

from app.config import OWNERS, TZ, log
from app.handlers import daget as dg
from app.utils import esc, kartu, zona

DILINDUNGI = ("tayang", "mengirim")
PER_HALAMAN = 8
MAKS_SESI = 20
BERAKHIR = "Sesi sudah berakhir. Silakan mulai kembali."

# "chat:pesan" -> {"lingkup", "pilih", "hal", "tinjau", "asal"}; hilang saat bot dimulai ulang
sesi = {}


def judul(lingkup):
    return f"DAGET {dg.JENIS[lingkup][1].upper()}" if lingkup in dg.JENIS else "SEMUA DAGET"


def isi(lingkup):
    """Nomor daget dalam lingkup, terbaru lebih dulu."""
    return sorted((no for no, d in dg.data["daget"].items()
                   if lingkup == "semua" or d.get("jenis") == lingkup), key=lambda n: -int(n))


def bisa_dihapus(lingkup):
    return [no for no in isi(lingkup) if dg.data["daget"][no]["status"] not in DILINDUNGI]


def tombol_hapus(lingkup):
    """Baris tombol untuk dipasang di halaman daftar. Kosong bila tidak ada yang bisa dihapus."""
    if not bisa_dihapus(lingkup):
        return []
    return [[Btn("☑️ Pilih & Hapus", callback_data=f"dm:pilih:{lingkup}"),
             Btn("🗑 Hapus Semua", callback_data=f"dm:bersih:{lingkup}")]]


def _asal(lingkup):
    return f"d:daftar:{lingkup}" if lingkup in dg.JENIS else "d:panel"


def _label(no, d):
    ikon = f" {dg.JENIS[d['jenis']][0]}" if d.get("jenis") else ""
    return f"{dg.STATUS[d['status']]} • #{no} • {datetime.fromtimestamp(d['dibuat'], TZ):%d/%m %H:%M} {zona()}{ikon}"


def halaman_pilih(s):
    lingkup = s["lingkup"]
    semua, bisa = isi(lingkup), bisa_dihapus(lingkup)
    s["pilih"] &= set(bisa)
    jumlah_hal = max(1, -(-len(semua) // PER_HALAMAN))
    s["hal"] = min(max(s["hal"], 0), jumlah_hal - 1)
    awal = s["hal"] * PER_HALAMAN
    tombol = []
    for no in semua[awal:awal + PER_HALAMAN]:
        tanda = ("✅" if no in s["pilih"] else "⬜") if no in bisa else "🔒"
        tombol.append([Btn(f"{tanda} {_label(no, dg.data['daget'][no])}",
                           callback_data=f"dm:cek:{lingkup}:{no}")])
    if jumlah_hal > 1:
        tombol.append([Btn("◀️", callback_data=f"dm:hal:{lingkup}:{(s['hal'] - 1) % jumlah_hal}"),
                       Btn(f"Halaman {s['hal'] + 1}/{jumlah_hal}", callback_data="dm:info"),
                       Btn("▶️", callback_data=f"dm:hal:{lingkup}:{(s['hal'] + 1) % jumlah_hal}")])
    if bisa:
        penuh = len(s["pilih"]) == len(bisa)
        tombol.append([Btn("⬜ Batalkan Semua" if penuh else "☑️ Pilih Semua",
                           callback_data=f"dm:semua:{lingkup}")])
        tombol.append([Btn(f"🗑 Hapus Terpilih ({len(s['pilih'])})", callback_data=f"dm:hapus:{lingkup}")])
    tombol.append([Btn("⬅️ Kembali", callback_data=_asal(lingkup))])
    baris = ["Ketuk daget yang ingin dihapus.",
             f"Terpilih: <b>{len(s['pilih'])}</b> dari <b>{len(bisa)}</b>"]
    if len(semua) > len(bisa):
        baris.append("<i>🔒 Daget yang masih tayang dilindungi.</i>")
    return kartu(f"☑️ PILIH {judul(lingkup)}", *baris), InlineKeyboardMarkup(tombol)


def konfirmasi(s, nomor):
    """Ringkasan sebelum menghapus. Status dicatat agar yang dihapus sama dengan yang ditinjau."""
    lingkup = s["lingkup"]
    s["tinjau"] = {no: dg.data["daget"][no]["status"] for no in nomor}
    status = list(s["tinjau"].values())
    rinci = "\n".join(f"{label}: <b>{status.count(k)}</b>"
                      for k, label in dg.STATUS.items() if k in status)
    baris = [f"Anda akan menghapus <b>{len(nomor)}</b> daget.", rinci]
    if "jadwal" in status:
        baris.append("⚠️ Daget terjadwal akan <b>batal dikirim</b>.")
    if "draf" in status:
        baris.append("⚠️ Draf beserta link di dalamnya akan hilang.")
    dilindungi = len(isi(lingkup)) - len(bisa_dihapus(lingkup))
    if dilindungi:
        baris.append(f"🔒 {dilindungi} daget yang masih tayang <b>tidak</b> ikut dihapus.")
    baris.append("<i>Tindakan ini tidak dapat dibatalkan. "
                 "Pesan yang sudah ada di grup/saluran tidak diubah.</i>")
    balik = f"dm:hal:{lingkup}:{s['hal']}" if s["asal"] == "pilih" else _asal(lingkup)
    return kartu("⚠️ KONFIRMASI PENGHAPUSAN", *baris), InlineKeyboardMarkup([
        [Btn(f"✅ Ya, Hapus {len(nomor)} Daget", callback_data=f"dm:ya:{lingkup}")],
        [Btn("✖️ Batal", callback_data=balik)]])


def hapus(tinjau):
    """Hapus daget yang sudah dikonfirmasi. Mengembalikan (terhapus, dilewati)."""
    terhapus = dilewati = 0
    for no, status in tinjau.items():
        d = dg.data["daget"].get(no)
        if not d:
            continue
        # status berubah sejak ditinjau: hanya lanjut bila kini sudah selesai
        if d["status"] in DILINDUNGI or d["status"] not in (status, "selesai"):
            dilewati += 1
            continue
        del dg.data["daget"][no]
        terhapus += 1
    if terhapus:
        dg.simpan()
    return terhapus, dilewati


def _sesi(kunci, lingkup):
    s = sesi.get(kunci)
    return s if s and s["lingkup"] == lingkup else None


def _baru(kunci, lingkup, asal):
    sesi.pop(kunci, None)
    while len(sesi) >= MAKS_SESI:
        del sesi[next(iter(sesi))]
    sesi[kunci] = {"lingkup": lingkup, "pilih": set(), "hal": 0, "tinjau": None, "asal": asal}
    return sesi[kunci]


async def klik_hapus_daget(update, ctx):
    q, chat = update.callback_query, update.effective_chat
    if q.from_user.id not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    if chat.type != "private":
        return await q.answer("Fitur daget hanya tersedia di chat pribadi.", show_alert=True)
    aksi, *arg = q.data.split(":")[1:]
    if aksi == "info":
        return await q.answer()
    lingkup = arg[0] if arg else None
    if lingkup != "semua" and lingkup not in dg.JENIS:
        return await q.answer(BERAKHIR, show_alert=True)
    kunci = f"{chat.id}:{q.message.message_id}"
    try:
        if aksi in ("pilih", "bersih"):
            nomor = bisa_dihapus(lingkup)
            if not nomor:
                await q.answer("Tidak ada daget yang dapat dihapus.", show_alert=True)
                return
            s = _baru(kunci, lingkup, "pilih" if aksi == "pilih" else "semua")
            await q.answer()
            return await dg._edit(q, *(halaman_pilih(s) if aksi == "pilih" else konfirmasi(s, nomor)))
        s = _sesi(kunci, lingkup)
        if not s:
            return await q.answer(BERAKHIR, show_alert=True)
        if aksi == "ya":
            if s["tinjau"] is None:  # konfirmasi lama atau sudah dibatalkan
                return await q.answer(BERAKHIR, show_alert=True)
            terhapus, dilewati = hapus(sesi.pop(kunci)["tinjau"])
            await q.answer(f"🗑 {terhapus} daget dihapus")
            baris = [f"<b>{terhapus}</b> daget berhasil dihapus dari daftar."]
            if dilewati:
                baris.append(f"{dilewati} daget dilewati karena statusnya berubah.")
            return await dg._edit(q, kartu("✅ PENGHAPUSAN SELESAI", *baris), InlineKeyboardMarkup(
                [[Btn("⬅️ Kembali", callback_data=_asal(lingkup))]]))
        s["tinjau"] = None  # kembali ke pilihan membatalkan konfirmasi sebelumnya
        if aksi == "cek":
            no = arg[1]
            if no not in bisa_dihapus(lingkup):
                ada = no in dg.data["daget"]
                await q.answer("Daget ini masih tayang. Tekan Tandai Habis atau Tarik lebih dulu."
                               if ada else "Daget sudah tidak ada.", show_alert=True)
            else:
                s["pilih"] ^= {no}
                await q.answer()
        elif aksi == "semua":
            bisa = set(bisa_dihapus(lingkup))
            s["pilih"] = set() if bisa <= s["pilih"] else bisa
            await q.answer()
        elif aksi == "hal":
            s["hal"] = int(arg[1])
            await q.answer()
        elif aksi == "hapus":
            s["pilih"] &= set(bisa_dihapus(lingkup))
            if not s["pilih"]:
                return await q.answer("Pilih minimal satu daget.", show_alert=True)
            await q.answer()
            return await dg._edit(q, *konfirmasi(s, sorted(s["pilih"], key=int)))
        await dg._edit(q, *halaman_pilih(s))
    except TelegramError as e:
        log.warning("Hapus daget gagal: %s", e.message)
        try:
            await chat.send_message(kartu("❌ GAGAL", esc(e.message)))
        except TelegramError:
            pass
