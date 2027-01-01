"""Saklar fitur dan kata terlarang."""
from app.database import grup, save
from app.utils import zona, bantuan, balas, esc, owner

@owner(hanya_grup=True)
async def saklar(update, ctx):
    fitur = update.effective_message.text.split()[0][1:].split("@")[0].lower()
    if not ctx.args or ctx.args[0].lower() not in ("on", "off"):
        return await bantuan(update, fitur)
    grup(update.effective_chat.id)[fitur] = ctx.args[0].lower() == "on"
    save()
    await balas(update, "✅ TERSIMPAN", f"{fitur}: <b>{ctx.args[0].upper()}</b>")


@owner(hanya_grup=True)
async def status(update, ctx):
    g = grup(update.effective_chat.id)
    on = lambda v: "🟢 Aktif" if v else "🔴 Mati"
    j = g["jadwal"]
    await balas(update, "📊 STATUS GRUP",
                f"Anti link: {on(g['antilink'])}", f"Anti promosi: {on(g['antipromo'])}",
                f"Anti spam: {on(g['antispam'])}", f"Sambutan: {on(g['sambut'])}",
                f"Jadwal: {f'{j[0]} - {j[1]} {zona()}' if j else 'mati'}")


@owner(hanya_grup=True)
async def tambahkata(update, ctx):
    g, k = grup(update.effective_chat.id), " ".join(ctx.args).lower()
    if not k:
        return await bantuan(update, "tambahkata")
    if k not in g["kata"]:
        g["kata"].append(k)
        save()
    await balas(update, "✅ DITAMBAHKAN", esc(k))


@owner(hanya_grup=True)
async def hapuskata(update, ctx):
    g, k = grup(update.effective_chat.id), " ".join(ctx.args).lower()
    if k not in g["kata"]:
        return await balas(update, "ℹ️ INFO", "Kata tidak ada di daftar.")
    g["kata"].remove(k)
    save()
    await balas(update, "🗑 DIHAPUS", esc(k))


@owner(hanya_grup=True)
async def daftarkata(update, ctx):
    await balas(update, "🚫 KATA TERLARANG", esc(", ".join(grup(update.effective_chat.id)["kata"])))
