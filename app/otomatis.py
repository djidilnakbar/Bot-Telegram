"""Bot khusus satu grup dan satu channel: dikenali otomatis, tempat lain diabaikan."""
from telegram.error import TelegramError
from telegram.ext import ApplicationHandlerStop

from app import jarak
from app.config import OWNERS, TARGET_CHANNEL, TARGET_GRUP, log
from app.handlers import channel as kanal
from app.utils import esc, kartu


def cocok(chat):
    target = TARGET_CHANNEL if chat.type == "channel" else TARGET_GRUP
    return (chat.username or "").lower() == target


async def kenali(ctx, chat):
    if chat.type not in ("group", "supergroup", "channel") or not cocok(chat):
        return
    channel, cid = chat.type == "channel", str(chat.id)
    baru = cid not in (kanal.data["channel"] if channel else jarak.simpanan["grup"])
    (kanal.atur if channel else jarak.atur)(chat.id, chat.title)
    if not baru:
        return
    jenis = "CHANNEL" if channel else "GRUP"
    log.info("%s terhubung: %s", jenis.title(), chat.title)
    for uid in OWNERS:
        try:
            await ctx.bot.send_message(uid, kartu(
                f"✅ {jenis} TERHUBUNG", f"<b>{esc(chat.title)}</b> siap dikelola.",
                "Pastikan bot berstatus admin dengan izin lengkap."))
        except TelegramError:
            pass  # owner belum pernah menekan /start


async def gerbang(update, ctx):
    """Dijalankan paling awal: pembaruan dari grup atau channel lain tidak diproses."""
    chat = update.effective_chat
    if not chat or chat.type == "private":
        return
    if not cocok(chat):
        raise ApplicationHandlerStop
    await kenali(ctx, chat)


async def cek_awal(ctx):
    for alamat in (TARGET_GRUP, TARGET_CHANNEL):
        try:
            await kenali(ctx, await ctx.bot.get_chat(f"@{alamat}"))
        except TelegramError as e:
            log.warning("Belum dapat terhubung ke @%s: %s", alamat, e.message)
