"""Saklar fitur dan kata terlarang."""
from app.database import grup, save
from app.utils import zona, bantuan, balas, esc, owner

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
    g = grup(update.effective_chat.id)
    on = lambda v: "🟢 Aktif" if v else "🔴 Nonaktif"
    j = g["jadwal"]
    await balas(update, "📊 STATUS GRUP",
                "<b>Perlindungan</b>\n"
                f"• Anti tautan: {on(g['antilink'])}\n• Anti promosi: {on(g['antipromo'])}\n"
                f"• Anti spam: {on(g['antispam'])}",
                f"<b>Layanan</b>\n• Sambutan anggota: {on(g['sambut'])}\n"
                f"• Jadwal operasional: {f'{j[0]} - {j[1]} {zona()}' if j else '🔴 Nonaktif'}")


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
        return await balas(update, "ℹ️ INFORMASI", "Kata tersebut tidak terdapat dalam daftar.")
    g["kata"].remove(k)
    save()
    await balas(update, "🗑 KATA DIHAPUS", f"<b>{esc(k)}</b> telah dikeluarkan dari daftar kata terlarang.")


@owner(hanya_grup=True)
async def daftarkata(update, ctx):
    await balas(update, "🚫 DAFTAR KATA TERLARANG", esc(", ".join(grup(update.effective_chat.id)["kata"])))
