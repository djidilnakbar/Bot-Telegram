"""Titik masuk bot: python main.py"""
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (Application, CallbackQueryHandler, ChatMemberHandler,
                          CommandHandler, Defaults, MessageHandler, filters)

from app.config import TOKEN, log
from app.handlers.catatan import simpan, catatan, lihat, hapuscatatan
from app.handlers.hapus import hapus, hapussemua, klik_hapus
from app.handlers.jadwal import buka_tutup, jadwal, cek_jadwal
from app.handlers.kalkulator import kalkulator, pm_hitung
from app.handlers.keamanan import saklar, status, tambahkata, hapuskata, daftarkata
from app.handlers.menu import cara, menu, klik_menu
from app.handlers.moderasi import moderasi
from app.handlers.pengguna import rekam
from app.handlers.pesan import pengumuman, sematkan
from app.handlers.sambutan import sambut
from app.handlers.tindakan import tindak

async def error(update, ctx):
    log.error("Error: %s", ctx.error, exc_info=ctx.error)


def main():
    app = Application.builder().token(TOKEN).defaults(Defaults(parse_mode=ParseMode.HTML)).build()
    perintah = {
        ("start", "menu"): menu, ("antilink", "antipromo", "antispam", "sambut"): saklar,
        "status": status, "hapus": hapus, "hapussemua": hapussemua, "bantuan": cara, "tambahkata": tambahkata, "hapuskata": hapuskata,
        "daftarkata": daftarkata, ("buka", "tutup"): buka_tutup, "jadwal": jadwal,
        "pengumuman": pengumuman, ("pin", "unpin", "unpinall"): sematkan,
        ("ban", "unban", "kick", "mute", "unmute", "resetwarn"): tindak,
        "simpan": simpan, "catatan": catatan, "lihat": lihat,
        "hapuscatatan": hapuscatatan, "hitung": kalkulator,
    }
    baru = filters.UpdateType.MESSAGE
    for cmd, fungsi in perintah.items():
        app.add_handler(CommandHandler(cmd, fungsi, filters=baru))
    app.add_handler(CallbackQueryHandler(klik_menu, pattern=r"^m:"))
    app.add_handler(CallbackQueryHandler(klik_hapus, pattern=r"^h:"))
    app.add_handler(ChatMemberHandler(sambut, ChatMemberHandler.CHAT_MEMBER))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND, pm_hitung))
    # grup 1: semua pesan grup diperiksa, termasuk perintah dari member dan pesan yang diedit
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & ~filters.StatusUpdate.ALL, moderasi), group=1)
    # grup -1: catat username lebih dulu
    app.add_handler(MessageHandler(filters.ChatType.GROUPS, rekam), group=-1)
    app.add_handler(ChatMemberHandler(rekam, ChatMemberHandler.CHAT_MEMBER), group=-1)
    app.add_error_handler(error)
    app.job_queue.run_repeating(cek_jadwal, interval=20, first=5,
                                job_kwargs={"misfire_grace_time": 20, "coalesce": True})
    log.info("Bot berjalan...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
