#!/bin/bash

# Menghentikan skrip jika terjadi kesalahan
set -e

# Mencetak pesan bahwa instalasi dependensi dimulai
echo "Menginstal dependensi dari requirements_aman.txt..."

# Menginstal dependensi menggunakan pip
pip install -r requirements_aman.txt

# Mencetak pesan bahwa bot akan dijalankan
echo "Menjalankan bot_aman.py..."

# Menjalankan skrip bot Python
python bot_aman.py
