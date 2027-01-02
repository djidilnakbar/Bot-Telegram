"""Sapaan member baru."""
from datetime import datetime

from telegram.error import TelegramError

from app.config import TZ
from app.database import grup, save
from app.handlers.channel_pro import sapa_masuk
from app.utils import bantuan, balas, esc, kartu, nama, owner, zona

BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember")


def teks_sambutan(user, judul_grup, g, jumlah=None):
    now = datetime.now(TZ)
    info = [f"👤 Nama: {nama(user)}"]
    if user.username:
        info.append(f"🔖 Username: @{esc(user.username)}")
    info.append(f"📅 Bergabung: {now.day} {BULAN[now.month - 1]} {now.year}, {now:%H:%M} {zona()}")
    if jumlah:
        info.append(f"👥 Anggota ke-<b>{jumlah}</b>")

    aturan = ["Menjaga sopan santun dan saling menghargai."]

    bagian = [
        f"Yth. {nama(user)},\nselamat datang di <b>{esc(judul_grup)}</b>. "
        "Suatu kehormatan Anda bergabung bersama kami.",
        "\n".join(info),
        "<b>📋 Tata Tertib</b>\n" + "\n".join(f"{n}. {a}" for n, a in enumerate(aturan, 1)),
    ]
    if g.get("jadwal"):
        a, b = g["jadwal"]
        bagian.append(f"🕒 Jam operasional: <b>{a} - {b} {zona()}</b>")
    bagian.append("Semoga betah dan memperoleh banyak manfaat. Terima kasih. 🙏")
    return kartu("🎉 SELAMAT DATANG", *bagian)


@owner(hanya_grup=True)
async def saklar_sambut(update, ctx):
    if not ctx.args or ctx.args[0].lower() not in ("on", "off"):
        return await bantuan(update, "sambut")
    nyala = ctx.args[0].lower() == "on"
    grup(update.effective_chat.id)["sambut"] = nyala
    save()
    await balas(update, "✅ PENGATURAN DIPERBARUI",
                f"Fitur <b>Sambutan Anggota Baru</b> kini {'diaktifkan' if nyala else 'dinonaktifkan'}.")


async def sambut(update, ctx):
    cm = update.chat_member
    lama, baru = cm.old_chat_member, cm.new_chat_member

    def anggota(m):
        return m.status in ("member", "administrator", "creator") or (
            m.status == "restricted" and m.is_member)

    if anggota(lama) or not anggota(baru) or baru.user.is_bot:
        return
    if cm.chat.type == "channel":
        return await sapa_masuk(ctx, cm.chat, baru.user)
    g = grup(cm.chat.id)
    if not g["sambut"]:
        return
    try:
        jumlah = await cm.chat.get_member_count()
    except TelegramError:
        jumlah = None
    await cm.chat.send_message(teks_sambutan(baru.user, cm.chat.title, g, jumlah))
