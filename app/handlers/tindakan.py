"""Ban, kick, bisukan."""
import re

from telegram import ChatPermissions

from app.config import OWNERS
from app.database import grup, save
from app.handlers.moderasi import bisukan
from app.utils import bantuan, balas, daftar_admin, nama, owner

@owner(hanya_grup=True)
async def tindak(update, ctx):
    msg, chat = update.effective_message, update.effective_chat
    cmd = msg.text.split()[0][1:].split("@")[0].lower()
    args, r = list(ctx.args), msg.reply_to_message
    # di grup topik, reply_to_message bisa berupa pesan pembuka topik
    if r and not r.forum_topic_created and not r.sender_chat:
        uid, label = r.from_user.id, nama(r.from_user)
    elif args and args[0].isdigit():
        uid = int(args.pop(0))
        label = f"<code>{uid}</code>"
    else:
        return await bantuan(update, cmd)
    if cmd in ("ban", "kick", "mute") and (uid in OWNERS or uid in await daftar_admin(chat)):
        return await balas(update, "⛔ DITOLAK", "Owner dan admin tidak bisa ditindak.")

    info = ""
    if cmd == "ban":
        await chat.ban_member(uid)
    elif cmd == "unban":
        await chat.unban_member(uid, only_if_banned=True)
    elif cmd == "kick":
        await chat.ban_member(uid)
        await chat.unban_member(uid)
    elif cmd == "mute":
        menit = None
        if args:
            m = re.fullmatch(r"([1-9]\d{0,3})([mjh])", args[0].lower())
            if not m:
                return await bantuan(update, "mute")
            menit = int(m[1]) * {"m": 1, "j": 60, "h": 1440}[m[2]]
        await bisukan(chat, uid, menit)
        info = f"Durasi: {args[0] if args else 'permanen'}"
    elif cmd == "unmute":
        await chat.restrict_member(uid, ChatPermissions.all_permissions())
    elif cmd == "resetwarn":
        grup(chat.id)["warn"].pop(str(uid), None)
        save()
    await balas(update, f"✅ {cmd.upper()} BERHASIL", f"Target: {label}", *([info] if info else []))
