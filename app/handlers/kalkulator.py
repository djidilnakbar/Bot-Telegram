"""Kalkulator aman (tanpa eval)."""
import ast
import operator

from app.config import OWNERS
from app.utils import balas, esc, isi_perintah, owner

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
       ast.USub: operator.neg, ast.UAdd: operator.pos}


def hitung(expr):
    e = expr.lower().replace("x", "*").replace("×", "*").replace("÷", "/")
    e = e.replace(":", "/").replace("^", "**").replace(",", ".").strip()
    if len(e) > 100:
        raise ValueError

    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6):
                raise ValueError
            hasil = OPS[type(n.op)](a, b)
            if isinstance(hasil, complex) or abs(hasil) > 1e100:
                raise ValueError
            return hasil
        raise ValueError

    h = ev(ast.parse(e, mode="eval").body)
    if isinstance(h, float):
        h = int(h) if h.is_integer() and abs(h) < 1e15 else float(f"{h:.12g}")
    return h


async def jawab_hitung(update, expr):
    try:
        await balas(update, "🧮 KALKULATOR", f"{esc(expr.strip())} = <b>{hitung(expr)}</b>")
    except ZeroDivisionError:
        await balas(update, "🧮 KALKULATOR", "Pembagian dengan angka nol tidak dapat dilakukan.")
    except (ValueError, SyntaxError, OverflowError, RecursionError):
        await balas(update, "🧮 KALKULATOR", "Format perhitungan tidak valid.", "Contoh: <code>1 + 1</code>")


@owner
async def kalkulator(update, ctx):
    await jawab_hitung(update, isi_perintah(update.effective_message).rstrip("= "))


async def pm_hitung(update, ctx):
    msg = update.effective_message
    if update.effective_user.id in OWNERS and msg.text.strip().endswith("="):
        await jawab_hitung(update, msg.text.strip()[:-1])


async def hitung_grup(update, ctx):
    """Pengelola bot dapat menghitung langsung di grup: 12 x 3 ="""
    msg, user = update.effective_message, update.effective_user
    teks = (msg.text or "").strip()
    if user and user.id in OWNERS and not msg.sender_chat and teks.endswith("="):
        await jawab_hitung(update, teks[:-1])
