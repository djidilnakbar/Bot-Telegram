"""Saklar fitur dan kata terlarang."""
from telegram.error import TelegramError

from app.database import grup, save
from app.handlers import blokir
from app.utils import zona, bantuan, balas, esc, owner, tandai_gagal

NAMA = {"antilink": "Anti Tautan", "antipromo": "Anti Promosi",
        "antispam": "Anti Spam", "sambut": "Sambutan Anggota Baru"}


@owner(hanya_grup=True)
async def saklar(update, ctx):
    fitur = update.effective_message.text.split()[0][1:].split("@")[0].lower()
    if not ctx.args or ctx.args[0].lower() not in ("on", "off"):
        return await bantuan(update, fitur)
    grup(update.effective_chat.id)[fitur] = ctx.args[0].lower() == "on"
    save()
    await balas(update, "✅ PENGATURAN DIPERBARUI",
                f"Fitur <b>{NAMA[fitur]}</b> kini "
                f"{'diaktifkan' if ctx.args[0].lower() == 'on' else 'dinonaktifkan'}.")


@owner(hanya_grup=True)
async def status(update, ctx):
    chat = update.effective_chat
    g = grup(chat.id)
    info = await ctx.bot.get_chat(chat.id)
    izin = info.permissions
    try:
        jumlah = await ctx.bot.get_chat_member_count(chat.id)
    except TelegramError:
        jumlah = "-"

    def titik(v):
        return "🟢" if v else "🔴"

    j = g["jadwal"]
    jadwal = f"{titik(j)} Jadwal Otomatis"
    if j:
        jadwal += f"\n      {j[0]} - {j[1]} {zona()}"
    terbuka = bool(izin and izin.can_send_messages)
    await balas(
        update, "📊 LAPORAN STATUS GRUP",
        f"🏷 <b>{esc(info.title)}</b>\n👥 Anggota: <b>{jumlah}</b>\n"
        f"{'🔓' if terbuka else '🔒'} Kondisi: <b>{'Terbuka' if terbuka else 'Tertutup'}</b>",
        "<b>🛡 PERLINDUNGAN</b>\n<blockquote>"
        f"{titik(g['antilink'])} Anti Tautan\n{titik(g['antipromo'])} Anti Promosi\n"
        f"{titik(g['antispam'])} Anti Spam\n"
        f"{titik(blokir.aktif(chat.id))} Blokir Saat Keluar</blockquote>\n"
        "<b>⚙️ LAYANAN</b>\n<blockquote>"
        f"{titik(g['sambut'])} Sambutan Anggota\n{jadwal}</blockquote>",
        "<i>🟢 Aktif   🔴 Nonaktif</i>")


@owner(hanya_grup=True)
async def tambahkata(update, ctx):
    g, k = grup(update.effective_chat.id), " ".join(ctx.args).lower()
    if not k:
        return await bantuan(update, "tambahkata")
    if k not in g["kata"]:
        g["kata"].append(k)
        save()
    await balas(update, "✅ KATA DITAMBAHKAN", f"<b>{esc(k)}</b> telah dimasukkan ke daftar kata terlarang.")


@owner(hanya_grup=True)
async def hapuskata(update, ctx):
    g, k = grup(update.effective_chat.id), " ".join(ctx.args).lower()
    if k not in g["kata"]:
        tandai_gagal(update.effective_message)
        return await balas(update, "ℹ️ INFORMASI", "Kata tersebut tidak terdapat dalam daftar.")
    g["kata"].remove(k)
    save()
    await balas(update, "🗑 KATA DIHAPUS", f"<b>{esc(k)}</b> telah dikeluarkan dari daftar kata terlarang.")


@owner(hanya_grup=True)
async def daftarkata(update, ctx):
    await balas(update, "🚫 DAFTAR KATA TERLARANG", esc(", ".join(grup(update.effective_chat.id)["kata"])))
