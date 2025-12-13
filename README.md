# Bot Telegram Klien Layanan Seluler

Bot Telegram ini menyediakan antarmuka untuk berinteraksi dengan penyedia layanan seluler Indonesia tertentu, memungkinkan pengguna untuk memeriksa pulsa, melihat paket, dan membeli paket baru langsung dari Telegram.

Bot ini dibuat dengan mengadaptasi logika dari proyek CLI `me-cli-sunset`.

---

## ⚠️ Peringatan Keamanan Kritis

Sebelum Anda melanjutkan, sangat penting bagi Anda untuk memahami hal berikut:

**Bot ini menyimpan token autentikasi pengguna dalam file teks biasa (`user_database.json`).**

File ini berisi semua informasi yang diperlukan untuk mengambil alih sesi pengguna yang telah login. Jika file ini diakses oleh pihak yang tidak berwenang, akun pengguna tersebut dapat disalahgunakan.

**Tindakan Pengamanan Wajib:**
1.  **Jalankan bot ini hanya di lingkungan yang aman dan tepercaya** (misalnya, server pribadi Anda atau komputer lokal). Jangan jalankan di layanan hosting bersama atau platform yang tidak aman.
2.  **Amankan file database** segera setelah pertama kali dijalankan dengan mengubah izinnya. Di lingkungan Linux/macOS, gunakan perintah berikut:
    ```bash
    chmod 600 user_database.json
    ```
    Ini memastikan bahwa hanya pengguna yang menjalankan bot yang dapat membaca atau menulis ke file tersebut.

**Dengan menggunakan bot ini, Anda menyatakan bahwa Anda memahami dan menerima risiko ini.**

---

## Penyiapan

### 1. Prasyarat
- Python 3.8+
- `pip` untuk menginstal paket

### 2. Kloning Repositori
```bash
git clone <URL_REPO_ANDA>
cd <NAMA_DIREKTORI_REPO>
```

### 3. Instal Dependensi
Jalankan perintah berikut untuk menginstal semua pustaka yang diperlukan:
```bash
pip install -r requirements.txt
```

### 4. Buat File `.env`
Bot ini memerlukan beberapa variabel lingkungan untuk terhubung ke API. Buat file bernama `.env` di direktori root proyek. Salin konten dari repositori `me-cli-sunset` asli atau dapatkan dari sumber yang relevan. File `.env` Anda harus terlihat seperti ini:

```ini
# URL API dari penyedia layanan
BASE_API_URL=https://xxxxxxxxxx
BASE_CIAM_URL=https://xxxxxxxxxx

# Kredensial otorisasi dasar (didapat dari sumber asli)
BASIC_AUTH=xxxxxxxxxx

# User Agent yang akan digunakan
UA="okhttp/4.11.0"

# Token Bot Telegram Anda
TELEGRAM_TOKEN="12345:ABCDE-Your-Telegram-Bot-Token-Here"
```

**Penting:** `TELEGRAM_TOKEN` adalah token yang Anda dapatkan dari [@BotFather](https://t.me/BotFather) di Telegram.

---

## Menjalankan Bot

Setelah Anda menyelesaikan semua langkah penyiapan, Anda dapat memulai bot dengan perintah sederhana:

```bash
python telegram_bot.py
```

Bot sekarang akan berjalan dan siap menerima perintah di Telegram. Pastikan untuk mengamankan `user_database.json` setelah pengguna pertama berhasil login.
