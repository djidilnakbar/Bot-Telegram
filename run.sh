#!/usr/bin/env bash
# Menjalankan bot, cek update GitHub, dan menyalakan ulang bila mati.
cd "$(dirname "$0")" || exit 1
command -v termux-wake-lock >/dev/null && termux-wake-lock
export GIT_TERMINAL_PROMPT=0
JEDA=${JEDA:-60}
PID=""
GAGAL=""

log() { echo "[$(date '+%H:%M:%S')] $*"; }
mulai() { VERSI=$(git rev-parse HEAD 2>/dev/null); python main.py & PID=$!; }
henti() { kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; }

cek_update() {
    git fetch -q || { log "Tidak bisa cek update"; return 1; }
    local lama baru
    lama=$(git rev-parse HEAD)
    baru=$(git rev-parse '@{u}') || return 1
    [ "$baru" = "$GAGAL" ] && return 1
    [ "$(git rev-list --count "HEAD..$baru")" -gt 0 ] || return 1
    log "Update ditemukan, memasang..."
    git merge -q --ff-only "$baru" || { GAGAL=$baru; log "Update gagal digabung"; return 1; }
    if ! pip install -q -r requirements.txt || ! python -m compileall -q main.py app; then
        git reset -q --keep "$lama"
        GAGAL=$baru
        log "Update bermasalah, kembali ke versi lama"
        return 1
    fi
    log "Update terpasang"
}

if [ "$1" = "update" ]; then
    cek_update || log "Tidak ada update yang dipasang"
    exit 0
fi

trap 'henti; exit 0' INT TERM
cek_update
# konfigurasi belum benar: buka pengaturan (hanya bila ada keyboard)
if ! python -c 'import app.config' 2>/dev/null; then
    if [ -t 0 ] && [ -f atur.py ]; then python atur.py || exit 78
    else python -c 'import app.config'; exit 1; fi
fi
mulai
while true; do
    sleep "$JEDA" & wait $!
    if cek_update || [ "$(git rev-parse HEAD 2>/dev/null)" != "$VERSI" ]; then
        henti; mulai
    elif ! kill -0 "$PID" 2>/dev/null; then
        wait "$PID"
        [ $? -eq 78 ] && { log "Konfigurasi salah. Jalankan: make setup"; exit 78; }
        log "Bot berhenti, menyalakan ulang..."
        mulai
    fi
done
