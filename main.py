"""Titik masuk bot: python main.py"""
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (Application, CallbackQueryHandler, ChatMemberHandler,
                          CommandHandler, Defaults, MessageHandler, filters)

from app import jarak, riwayat
from app.antiganda import kunci_tunggal, sekali
from app.handlers.grup import pilih_grup, tambah_grup
from app.jarak import klik_grup
from app.config import TOKEN, log
from app.handlers.hapus import (hapus, purge, hapususer, hapussemua, klik_hapus,
                                rekam_pesan, simpan_riwayat)
from app.handlers.blokir import keluar, klik_blokir, menu_channel, blokirkeluar, blokirchannel, terblokir
from app.handlers.balas import (balas_tautan, pesan_tautan, terima_balasan,
                                SARING_TAUTAN, SARING_ISI)
from app.handlers.daget import daget, klik_daget, tempel, jawab, cek_daget, SARING_DANA, SARING_JAWAB
from app.handlers.daget_hapus import klik_hapus_daget
from app.handlers.catatan import simpan, catatan, lihat, hapuscatatan
from app.handlers.channel import (channel, tambahchannel, lepaschannel, post, unpinchannel,
                                  hapuspost, hapussemuapost, klik_channel, status_bot)
from app.handlers.channel_pro import (tandatangan, jadwalpost, antrian, batalpost,
                                      cek_antrian, editpost, polling, infochannel, sambutchannel)
from app.handlers.jadwal import buka_tutup, jadwal, cek_jadwal, klik_buka
from app.handlers.kalkulator import kalkulator, pm_hitung, hitung_grup
from app.handlers.menu import menu, klik_menu, klik_perintah, terima_isian
from app.handlers.pengguna import rekam
from app.handlers.pesan import pengumuman, sematkan
from app.handlers.sambutan import sambut, saklar_sambut
from app.handlers.tindakan import tindak

async def error(update, ctx):
    log.error("Error: %s", ctx.error, exc_info=ctx.error)


async def siap(app):
    jarak.NAMA_BOT = app.bot.username


async def tutup(app):
    riwayat.simpan()


def main():
    kunci = kunci_tunggal(TOKEN)  # noqa: F841 (ditahan selama bot hidup)
    app = Application.builder().token(TOKEN).defaults(Defaults(parse_mode=ParseMode.HTML)) \
        .post_init(siap).post_shutdown(tutup).build()
    perintah = {
        ("start", "menu"): menu, "grup": pilih_grup, "tambahgrup": tambah_grup, "sambut": saklar_sambut,
        ("buka", "tutup"): buka_tutup, "jadwal": jadwal,
        "pengumuman": pengumuman, ("pin", "unpin", "unpinall"): sematkan,
        ("ban", "unban", "kick", "mute", "unmute"): tindak,
        "simpan": simpan, "catatan": catatan, "lihat": lihat,
        "hapuscatatan": hapuscatatan, "hitung": kalkulator,
        "hapus": hapus, "purge": purge, "hapususer": hapususer, "hapussemua": hapussemua,
        "channel": channel, "tambahchannel": tambahchannel, "lepaschannel": lepaschannel,
        ("post", "postpin"): post, "unpinchannel": unpinchannel,
        "hapuspost": hapuspost, "hapussemuapost": hapussemuapost,
        "tandatangan": tandatangan, "jadwalpost": jadwalpost, "antrian": antrian,
        "batalpost": batalpost, "editpost": editpost, "polling": polling,
        "infochannel": infochannel, "sambutchannel": sambutchannel,
        "balas": balas_tautan,
        "blokirkeluar": blokirkeluar, "blokirchannel": blokirchannel, "terblokir": terblokir,
        "daget": daget,
    }
    # daftar fungsi per perintah, dipakai juga oleh tombol menu
    app.bot_data["perintah"] = {c: f for k, f in perintah.items()
                                for c in ((k,) if isinstance(k, str) else k)}
    baru = filters.UpdateType.MESSAGE
    for cmd, fungsi in perintah.items():
        app.add_handler(CommandHandler(cmd, fungsi, filters=baru))
    app.add_handler(CallbackQueryHandler(sekali(klik_menu), pattern=r"^m:"))
    app.add_handler(CallbackQueryHandler(sekali(klik_perintah), pattern=r"^x:"))
    app.add_handler(MessageHandler(filters.REPLY & ~filters.COMMAND & baru, terima_isian), group=2)
    app.add_handler(CallbackQueryHandler(sekali(klik_hapus), pattern=r"^h:"))
    app.add_handler(CallbackQueryHandler(sekali(klik_buka), pattern=r"^j:buka$"))
    app.add_handler(CallbackQueryHandler(sekali(klik_channel), pattern=r"^c:"))
    app.add_handler(CallbackQueryHandler(sekali(klik_grup), pattern=r"^g:"))
    app.add_handler(CallbackQueryHandler(sekali(klik_blokir), pattern=r"^b:"))
    app.add_handler(CallbackQueryHandler(sekali(klik_daget), pattern=r"^d:"))
    app.add_handler(CallbackQueryHandler(sekali(klik_hapus_daget), pattern=r"^dm:"))
    # daget (khusus chat pribadi); tempelan link harus sebelum kalkulator
    app.add_handler(MessageHandler(SARING_DANA, tempel))
    app.add_handler(MessageHandler(SARING_JAWAB, jawab), group=5)
    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST
                                   & filters.Regex(r"^/(menu|terblokir)(@\w+)?$"), menu_channel))
    # grup 4: terpisah dari sambutan; tidak menahan pembaruan lain saat Telegram minta jeda
    app.add_handler(ChatMemberHandler(keluar, ChatMemberHandler.CHAT_MEMBER, block=False), group=4)
    app.add_handler(ChatMemberHandler(status_bot, ChatMemberHandler.MY_CHAT_MEMBER))
    app.add_handler(ChatMemberHandler(sambut, ChatMemberHandler.CHAT_MEMBER))
    # balas lewat Salin Tautan (khusus chat pribadi); harus sebelum kalkulator
    app.add_handler(MessageHandler(SARING_TAUTAN, pesan_tautan))
    app.add_handler(MessageHandler(SARING_ISI, terima_balasan), group=3)
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND, pm_hitung))
    # grup 1: kalkulator cepat pengelola di grup, termasuk pesan yang diedit
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & filters.TEXT, hitung_grup), group=1)
    # grup -1: catat username lebih dulu
    app.add_handler(MessageHandler(filters.ChatType.GROUPS, rekam), group=-1)
    app.add_handler(ChatMemberHandler(rekam, ChatMemberHandler.CHAT_MEMBER), group=-1)
    # grup -2: catat ID setiap pesan grup untuk fitur hapus
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & baru, rekam_pesan), group=-2)
    app.add_error_handler(error)
    app.job_queue.run_repeating(simpan_riwayat, interval=30, first=30)
    app.job_queue.run_repeating(cek_jadwal, interval=20, first=5,
                                job_kwargs={"misfire_grace_time": 20, "coalesce": True})
    app.job_queue.run_repeating(cek_antrian, interval=20, first=10,
                                job_kwargs={"misfire_grace_time": 20, "coalesce": True})
    app.job_queue.run_repeating(cek_daget, interval=20, first=15,
                                job_kwargs={"misfire_grace_time": 20, "coalesce": True})
    log.info("Bot berjalan...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
