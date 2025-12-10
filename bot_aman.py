# bot_aman.py

import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Ganti 'TOKEN_BOT_ANDA_DISINI' dengan token yang Anda dapatkan dari BotFather
TOKEN = "TOKEN_BOT_ANDA_DISINI"

# Mengaktifkan logging untuk melihat error
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

# Fungsi ini akan dipanggil ketika seseorang mengirim perintah /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Mengirim pesan sapaan ketika perintah /start dikeluarkan."""
    user = update.effective_user
    await update.message.reply_html(
        rf"Halo {user.mention_html()}! Saya adalah bot aman Anda.",
    )

def main() -> None:
    """Mulai bot."""
    # Buat objek Application dengan token bot Anda
    application = Application.builder().token(TOKEN).build()

    # Daftarkan handler untuk perintah /start
    application.add_handler(CommandHandler("start", start))

    # Mulai bot (bot akan terus berjalan sampai Anda menghentikannya)
    print("Bot sedang berjalan... Tekan Ctrl-C untuk berhenti.")
    application.run_polling()

if __name__ == "__main__":
    main()
