"""Anti culik: kurangi jejak anggota yang bisa dipanen dari grup."""
from telegram.error import TelegramError

from app.config import OWNERS, log
from app.database import grup
from app.utils import daftar_admin


async def anticulik(update, ctx):
    msg, chat = update.effective_message, update.effective_chat
    if not grup(chat.id)["anticulik"]:
        return
    try:
        pengundang = msg.from_user
        bots = [u for u in (msg.new_chat_members or ()) if u.is_bot and u.id != ctx.bot.id]
        if bots and pengundang and pengundang.id not in OWNERS \
                and pengundang.id not in await daftar_admin(chat):
            for bot in bots:  # bot asing yang dimasukkan anggota biasa
                await chat.ban_member(bot.id)
        await msg.delete()  # hapus notifikasi bergabung/keluar
    except TelegramError as e:
        log.warning("Anti culik gagal di %s: %s", chat.id, e.message)
