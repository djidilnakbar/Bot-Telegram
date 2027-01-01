"""Kendali grup dari chat pribadi: pilih grup, lalu jalankan perintahnya dari sana."""
import json
from types import SimpleNamespace

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.error import BadRequest, Forbidden, TelegramError

from app.config import OWNERS, ROOT
from app.database import data, save

BERKAS = ROOT / "grup.json"
try:
    simpanan = json.loads(BERKAS.read_text("utf-8"))
except (OSError, ValueError):
    simpanan = {}
simpanan.setdefault("grup", {})   # id grup -> nama
simpanan.setdefault("aktif", {})  # id owner -> id grup
simpanan.setdefault("hapus", [])  # id grup yang dihapus owner dari daftar

NAMA_BOT = ""  # diisi saat bot mulai
HAK_ADMIN = "delete_messages+restrict_members+invite_users+pin_messages"

HANYA_DI_GRUP = ("pin", "purge", "hapussemua")  # butuh pesan atau konfirmasi di grup
BUTUH_POSISI = ("hapus", "hapususer")           # butuh nomor pesan terakhir di grup
PAKAI_BALASAN = ("pengumuman", "simpan")        # pesan yang dibalas hanya sumber teks


def simpan():
    tmp = BERKAS.with_suffix(".tmp")
    tmp.write_text(json.dumps(simpanan, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(BERKAS)


def daftarkan(chat):
    if chat.type in ("group", "supergroup") and str(chat.id) not in simpanan["hapus"] \
            and simpanan["grup"].get(str(chat.id)) != chat.title:
        simpanan["grup"][str(chat.id)] = chat.title
        simpan()


def aktif(uid):
    cid = str(simpanan["aktif"].get(str(uid)))
    return int(cid) if cid in simpanan["grup"] else None  # hanya pilihan owner sendiri


def pulihkan(chat):
    """Munculkan lagi grup yang pernah dihapus dari daftar."""
    if str(chat.id) in simpanan["hapus"]:
        simpanan["hapus"].remove(str(chat.id))
        simpan()
    daftarkan(chat)


def buang(cid):
    simpanan["grup"].pop(cid, None)
    if cid not in simpanan["hapus"]:
        simpanan["hapus"].append(cid)
    for uid in [u for u, c in simpanan["aktif"].items() if str(c) == cid]:
        del simpanan["aktif"][uid]
    simpan()


def label(cid):
    """Nama grup; bila ada yang kembar, diberi 4 angka terakhir ID."""
    nama = simpanan["grup"][cid]
    kembar = list(simpanan["grup"].values()).count(nama) > 1
    return f"{nama} (…{cid[-4:]})" if kembar else nama


def tombol(uid):
    pilih = aktif(uid)
    baris = [[Btn(("✅ " if int(c) == pilih else "👥 ") + label(c), callback_data=f"g:{c}")]
             for c in simpanan["grup"]]
    if baris:
        baris.append([Btn("🗑 Hapus Grup", callback_data="g:menu")])
    baris.append([Btn("🔗 Daftarkan lewat Tautan", callback_data="x:tambahgrup")])
    if NAMA_BOT:
        baris.append([Btn("➕ Tambahkan Bot ke Grup",
                          url=f"https://t.me/{NAMA_BOT}?startgroup=true&admin={HAK_ADMIN}")])
    return InlineKeyboardMarkup(baris)


TEKS_PILIH = ("👥 PILIH GRUP", "Perintah grup dari chat pribadi berlaku untuk grup bertanda ✅.")


async def menu_hapus(q, aksi, cid):
    """Layar hapus grup: daftar -> konfirmasi -> hasil, semua di pesan yang sama."""
    from app.utils import esc, kartu  # di sini agar impor tidak berputar

    async def layar(judul, isi, baris):
        try:
            await q.edit_message_text(kartu(judul, isi), reply_markup=InlineKeyboardMarkup(baris))
        except BadRequest as e:
            if "not modified" not in e.message.lower():
                raise

    kembali = [Btn("⬅️ Kembali", callback_data="g:kembali")]
    if aksi == "kembali":
        await q.answer()
        return await layar(*TEKS_PILIH, tombol(q.from_user.id).inline_keyboard)
    if aksi == "menu":
        await q.answer()
        return await layar("🗑 HAPUS GRUP", "Pilih grup yang ingin dihapus.",
                           [[Btn("🗑 " + label(c), callback_data=f"g:tanya:{c}")]
                            for c in simpanan["grup"]] + [kembali])
    if cid not in simpanan["grup"]:
        return await q.answer("Grup tidak ditemukan. Kirim /grup lagi.", show_alert=True)
    nama = esc(simpanan["grup"][cid])
    if aksi == "tanya":
        await q.answer()
        return await layar(
            "⚠️ KONFIRMASI", f"Grup: <b>{nama}</b>\nID: <code>{cid}</code>\n\n"
            "<b>Hapus dari daftar</b>: bot tetap di grup dan tetap menjaganya.\n"
            "<b>Keluarkan bot</b>: bot keluar dari grup dan pengaturan grup ini dihapus.\n\n"
            "<i>Grup Telegram-nya sendiri tidak ikut terhapus.</i>",
            [[Btn("📋 Hapus dari Daftar", callback_data=f"g:daftar:{cid}")],
             [Btn("🚪 Keluarkan Bot", callback_data=f"g:keluar:{cid}")],
             [Btn("✖️ Batal", callback_data="g:menu")]])
    if aksi == "keluar":
        buang(cid)  # lebih dulu, agar pesan "bot keluar" tidak mendaftarkannya lagi
        try:
            await q.get_bot().leave_chat(int(cid))
        except Forbidden:
            pass  # bot memang sudah tidak di grup
        except TelegramError as e:
            if "chat not found" not in e.message.lower():
                simpanan["hapus"].remove(cid)
                simpanan["grup"][cid] = nama
                simpan()
                return await q.answer(f"❌ Gagal: {e.message}"[:200], show_alert=True)
        if data.pop(cid, None) is not None:
            save()
        hasil = f"Bot telah keluar dari <b>{nama}</b>."
    elif aksi == "daftar":
        buang(cid)
        hasil = (f"<b>{nama}</b> telah dihapus dari daftar.\n\n"
                 "Untuk memunculkannya lagi, kirim /grup di grup tersebut.")
    else:
        return await q.answer()
    await q.answer("✅ Selesai")
    await layar("✅ GRUP DIHAPUS", hasil, [kembali])


class Pesan:
    def __init__(self, asli):
        self._asli = asli

    def __getattr__(self, atribut):
        return getattr(self._asli, atribut)


async def alihkan(update, ctx, cmd, cid):
    """Buat update yang bekerja pada grup; balasan bot tetap masuk ke chat pribadi."""
    grup = await ctx.bot.get_chat(cid)
    msg = update.effective_message
    if not hasattr(msg, "dari_isian"):
        msg = Pesan(msg)
    if cmd not in PAKAI_BALASAN:
        msg.reply_to_message = None  # pesan pribadi tidak boleh dianggap pesan grup
    if cmd in BUTUH_POSISI:
        tanda = await ctx.bot.send_message(cid, "⏳", disable_notification=True)
        msg.message_id, msg.chat_id, msg.chat = tanda.message_id, cid, grup
    return SimpleNamespace(effective_message=msg, effective_user=update.effective_user,
                           effective_chat=grup, callback_query=None)


async def daftar_grup(ctx):
    """Lengkapi daftar dengan grup lama yang sudah tersimpan di data.json."""
    for cid in [c for c in data if c.startswith("-") and c not in simpanan["grup"]]:
        try:
            daftarkan(await ctx.bot.get_chat(int(cid)))
        except TelegramError:
            pass  # bot sudah keluar dari grup itu


async def klik_grup(update, ctx):
    q = update.callback_query
    if q.from_user.id not in OWNERS:
        return await q.answer("🔒 AKSES TERBATAS", show_alert=True)
    aksi, _, cid = q.data[2:].partition(":")
    if aksi in ("menu", "kembali", "tanya", "daftar", "keluar"):
        return await menu_hapus(q, aksi, cid)
    cid = aksi
    if cid not in simpanan["grup"]:
        return await q.answer("Grup tidak ditemukan. Kirim /grup lagi.", show_alert=True)
    simpanan["aktif"][str(q.from_user.id)] = int(cid)
    simpan()
    await q.answer(f"✅ Grup aktif: {simpanan['grup'][cid]}"[:200])
    try:
        await q.edit_message_reply_markup(tombol(q.from_user.id))
    except TelegramError:
        pass  # pilihan tidak berubah
