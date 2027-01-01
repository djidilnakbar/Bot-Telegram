"""Pengaturan awal: python atur.py (mengisi .env dengan aman)."""
import json
import os
import sys
import urllib.error
import urllib.request
from getpass import getpass
from pathlib import Path

from app.validasi import KODE_KONFIG, baca_owner, token_sah

ENV = Path(__file__).resolve().parent / ".env"


def baca_env() -> dict:
    if not ENV.exists():
        return {}
    baris = (b.split("=", 1) for b in ENV.read_text().splitlines()
             if "=" in b and not b.lstrip().startswith("#"))
    return {k.strip(): v.strip() for k, v in baris}


def cek_token(token: str):
    """(True, username), (False, None) bila ditolak, (None, None) bila jaringan gagal."""
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getMe", timeout=15) as r:
            return True, json.load(r)["result"]["username"]
    except urllib.error.HTTPError as e:
        return (False, None) if e.code in (401, 404) else (None, None)
    except (OSError, ValueError, KeyError):
        return None, None


def main():
    isi = baca_env()
    print("\n=== Pengaturan Bot ===\n")
    while True:
        lama = isi.get("BOT_TOKEN", "")
        petunjuk = " (Enter = pakai yang lama)" if token_sah(lama) else ""
        token = getpass(f"Token @BotFather{petunjuk}, tidak ditampilkan: ").strip() or lama
        if not token_sah(token):
            print("✗ Format salah. Contoh bentuk: 123456789:AAxxxx...\n")
            continue
        sah, nama = cek_token(token)
        if sah is False:
            print("✗ Token ditolak Telegram. Salin ulang dari @BotFather.\n")
            continue
        print(f"✓ Terhubung ke @{nama}" if sah else "! Jaringan gagal, token belum diverifikasi.")
        break
    while True:
        lama = isi.get("OWNER_IDS", "")
        petunjuk = " (Enter = pakai yang lama)" if baca_owner(lama) else ""
        owner = input(f"ID owner, pisahkan koma{petunjuk}: ").strip() or lama
        if baca_owner(owner):
            break
        print("✗ ID harus angka, misalnya 11111111,22222222\n")
    isi.update(BOT_TOKEN=token, OWNER_IDS=owner)
    isi.setdefault("TIMEZONE", "Asia/Jakarta")
    sementara = ENV.with_name(".env.tmp")
    with open(sementara, "w", opener=lambda p, f: os.open(p, f, 0o600)) as berkas:
        berkas.write("".join(f"{k}={v}\n" for k, v in isi.items()))
    os.replace(sementara, ENV)
    print("✓ Tersimpan di .env\n")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nDibatalkan.")
        sys.exit(KODE_KONFIG)
