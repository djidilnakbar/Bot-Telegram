"""Pemeriksaan format konfigurasi (tanpa jaringan)."""
import re

KODE_KONFIG = 78  # kode keluar: konfigurasi salah, jangan dinyalakan ulang
POLA_TOKEN = re.compile(r"\d{6,12}:[A-Za-z0-9_-]{30,}")


def token_sah(token: str) -> bool:
    return bool(POLA_TOKEN.fullmatch(token))


def baca_owner(teks: str) -> set[int]:
    """Himpunan ID owner; kosong bila ada isian yang tidak sah."""
    bagian = [x.strip() for x in teks.split(",") if x.strip()]
    if not all(x.isascii() and x.isdigit() for x in bagian):
        return set()
    hasil = {int(x) for x in bagian}
    return set() if hasil == {123456789, 987654321} else hasil  # ID contoh
