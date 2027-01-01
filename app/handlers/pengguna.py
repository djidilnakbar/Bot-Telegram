"""Mencatat username member dan menentukan target moderasi.

Telegram tidak mengizinkan bot mencari ID dari username, jadi bot menyimpan
username setiap member yang pernah terlihat di grup.
"""
from telegram.error import TelegramError

from app import jarak
from app.database import grup, save


def catat(chat_id, user):
    if not user or not user.username or user.is_bot:
        return
    daftar = grup(chat_id).setdefault("user", {})
    kunci = user.username.lower()
    if daftar.get(kunci) == user.id:
        return
    for lama in [k for k, v in daftar.items() if v == user.id]:
        del daftar[lama]  # username lama sudah diganti
    daftar[kunci] = user.id
    save()


async def rekam(update, ctx):
    cm = update.chat_member
    if cm:
        if cm.chat.type == "channel":
            return
        return catat(cm.chat.id, cm.new_chat_member.user)
    msg = update.effective_message
    jarak.daftarkan(msg.chat)
    r = msg.reply_to_message
    for user in (msg.from_user, r and r.from_user, *(msg.new_chat_members or ())):
        catat(msg.chat_id, user)


async def _dari_id(chat, uid):
    try:
        return (await chat.get_member(uid)).user
    except TelegramError:
        return None


async def cari_target(update, ctx):
    """Kembalikan (id, user atau None, sisa argumen, pesan gagal)."""
    msg, chat = update.effective_message, update.effective_chat
    args, r = list(ctx.args), msg.reply_to_message

    for e in msg.entities:  # nama yang di-tag tanpa username
        if e.type == "text_mention":
            return e.user.id, e.user, args[-1:] if args and args[-1][0].isdigit() else [], None

    if args and args[0].startswith("@"):
        kunci = args.pop(0)[1:].lower()
        uid = grup(chat.id).get("user", {}).get(kunci)
        user = await _dari_id(chat, uid) if uid else None
        if user and (user.username or "").lower() == kunci:
            return uid, user, args, None
        return None, None, args, "Username tersebut belum dikenali. Silakan gunakan ID atau balas pesan anggota."

    if args and args[0].isdigit() and len(args[0]) >= 5:
        uid = int(args.pop(0))
        return uid, await _dari_id(chat, uid), args, None

    if r and not r.forum_topic_created and not r.sender_chat:
        if r.from_user.id == ctx.bot.id:  # membalas teguran bot
            for e in r.entities:
                if e.type == "text_mention":
                    return e.user.id, e.user, args, None
        else:
            return r.from_user.id, r.from_user, args, None
    return None, None, args, None
