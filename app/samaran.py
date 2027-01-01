"""Bongkar promosi yang disamarkan: huruf hias, angka pengganti huruf, simbol pemisah."""
import re
import unicodedata

# huruf Kiril/Yunani/kecil-kapital yang mirip Latin
MIRIP = str.maketrans("аеорсухіјѕԁοαερνιᴀʙᴄᴅᴇɢʜɪᴊᴋʟᴍɴᴏᴘʀᴛᴜᴠᴡʏᴢ",
                      "aeopcyxijsdoaepviabcdeghijklmnoprtuvwyz")
# huruf emoji dalam kotak atau lingkaran (🅰, 🅹, 🇯) yang tidak diubah NFKC
for awal in (0x1F150, 0x1F170, 0x1F1E6):
    MIRIP.update({awal + n: chr(97 + n) for n in range(26)})
LEET = ("013456789@$!|", "oieasgtbgasil")
ANGKA = {"nol": "0", "kosong": "0", "satu": "1", "dua": "2", "tiga": "3", "empat": "4",
         "lima": "5", "enam": "6", "tujuh": "7", "delapan": "8", "sembilan": "9"}
RE_LINK_SAMAR = re.compile(
    r"\b[a-z0-9-]{2,}\s*(?:\(\s*\.\s*\)|\[\s*\.\s*\]|\btitik\b|\bdot\b)\s*(?:com|net|id|me|xyz|co|link|site|online|shop|vip|club|app|ly|gg)\b"
    r"|\b(?:t|wa)\s*(?:[,·•/]|titik|dot)\s*me\b")
RE_NOMOR_SAMAR = re.compile(r"(?<!\d)(?:\+?62|0)8\d{8,11}(?!\d)")


def dasar(teks):
    t = unicodedata.normalize("NFKD", teks).lower()
    t = "".join(c for c in t if unicodedata.category(c) not in ("Cf", "Mn", "Me"))
    return unicodedata.normalize("NFKC", t).translate(MIRIP)


def varian(teks):
    """Beberapa bacaan dari teks yang sama (angka 1 bisa berarti i atau l)."""
    t = dasar(teks)
    hasil = [t]
    for ganti in (LEET[1], LEET[1].replace("i", "l", 1)):
        tabel = str.maketrans(LEET[0], ganti)
        # hanya kata yang memuat huruf; harga atau jam tidak ikut diubah
        hasil.append(" ".join(k.translate(tabel) if re.search("[a-z]", k) else k for k in t.split()))
    return hasil + [re.sub(r"([a-z])\1{2,}", r"\1", v) for v in hasil]


def cari_kata(teks, daftar):
    kunci = {re.sub(r"[\W_]", "", k): k for k in daftar}
    for v in varian(teks):
        for k in daftar:
            if re.search(rf"(?<!\w){re.escape(k)}(?:an|nya|in)?(?!\w)", v):
                return True
        # kata yang dipecah: "ju.al", "g a c o r", "pro 🔥 mo"
        potong = re.findall(r"[^\W_]+", v)
        for i in range(len(potong)):
            gabung, pendek = "", False
            for p in potong[i:i + 12]:
                pendek = pendek or len(p) <= 2
                gabung += p
                if gabung != p and pendek and len(gabung) >= 4 and gabung in kunci:
                    return True
    return False


def link_samar(teks):
    return bool(RE_LINK_SAMAR.search(dasar(teks)))


def nomor_samar(teks):
    t = re.sub(r"\b(" + "|".join(ANGKA) + r")\b", lambda m: ANGKA[m[1]], dasar(teks))
    t = re.sub(r"(?<=\d)[^a-z0-9:]{0,4}(?=\d)", "", t)
    t = re.sub(r"(?<=\d)o|o(?=\d)", "0", t)
    return bool(RE_NOMOR_SAMAR.search(t))
