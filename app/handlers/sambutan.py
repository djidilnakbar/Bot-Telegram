"""Sapaan member baru."""
from app.database import grup
from app.utils import esc, kartu, nama

async def sambut(update, ctx):
    cm = update.chat_member
    lama, baru = cm.old_chat_member, cm.new_chat_member

    def anggota(m):
        return m.status in ("member", "administrator", "creator") or (
            m.status == "restricted" and m.is_member)

    if anggota(lama) or not anggota(baru) or baru.user.is_bot:
        return
    if grup(cm.chat.id)["sambut"]:
        await cm.chat.send_message(kartu(
            "👋 SELAMAT DATANG", f"Halo, {nama(baru.user)}.",
            f"Selamat bergabung di <b>{esc(cm.chat.title)}</b>.",
            "Demi kenyamanan bersama, mohon tidak mengirim tautan, promosi, maupun spam.",
            "Semoga Anda betah."))
