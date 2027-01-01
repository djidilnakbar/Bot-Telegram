# Perintah bot. Ketik: make
.PHONY: help install setup run update
.DEFAULT_GOAL := help

help:
	@echo "make install  - pasang library"
	@echo "make setup    - isi token dan ID owner"
	@echo "make run      - jalankan bot + update otomatis"
	@echo "make update   - ambil update sekarang"

install:
	@pip install -r requirements.txt

setup:
	@python atur.py

run:
	@bash run.sh

update:
	@bash run.sh update
