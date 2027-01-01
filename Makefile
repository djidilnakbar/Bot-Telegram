# Perintah bot. Ketik: make
.PHONY: help install run update
.DEFAULT_GOAL := help

help:
	@echo "make install  - pasang library"
	@echo "make run      - jalankan bot + update otomatis"
	@echo "make update   - ambil update sekarang"

install:
	@pip install -r requirements.txt
	@test -f .env || cp .env.example .env

run:
	@bash run.sh

update:
	@bash run.sh update
