# telegram_bot.py
"""
Bot Telegram untuk Klien Layanan Seluler.

PERINGATAN KEAMANAN:
Bot ini menyimpan token autentikasi pengguna, termasuk refresh token, dalam file teks biasa
bernama `user_database.json`. File ini sangat sensitif. Jika file ini bocor,
akun pengguna yang terdaftar di bot dapat diambil alih.

Pastikan untuk:
1. Menjalankan bot ini di lingkungan yang aman dan tepercaya.
2. Melindungi file `user_database.json` dengan izin file yang ketat (misalnya, `chmod 600`).
3. Menggunakan variabel lingkungan untuk token bot dan kredensial sensitif lainnya.
"""
import logging
import os
import json
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# Impor fungsi-fungsi
from app.client.ciam import get_otp, submit_otp
from app.client.engsel import get_balance, get_profile, get_transaction_history, get_package_details, get_family
from app.client.purchase.balance import settlement_balance
from app.service.auth import AuthInstance
from app.type_dict import PaymentItem

# --- Konfigurasi ---
TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
USER_DB_FILE = "user_database.json"

# States untuk ConversationHandlers
WAITING_PHONE, WAITING_OTP = range(2)
SELECTING_PACKAGE, CONFIRMING_PURCHASE = range(2, 4)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Fungsi Bantuan ---
def load_user_db():
    if not os.path.exists(USER_DB_FILE): return {}
    try:
        with open(USER_DB_FILE, "r") as f: return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError): return {}

def save_user_db(db):
    with open(USER_DB_FILE, "w") as f: json.dump(db, f, indent=4)

def get_user_tokens(user_id):
    return load_user_db().get(str(user_id), {}).get("tokens")

# --- Handlers Menu Utama ---
async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, message_text=None):
    menu_text = message_text or "Pilih salah satu menu di bawah ini:"
    keyboard = [
        [InlineKeyboardButton("💰 Cek Pulsa", callback_data="check_balance")],
        [InlineKeyboardButton("📦 Paket Saya", callback_data="my_packages")],
        [InlineKeyboardButton("🔥 Beli Paket Hot", callback_data="purchase_start")],
        [InlineKeyboardButton("📜 Riwayat Transaksi", callback_data="transaction_history")],
        [InlineKeyboardButton("🚪 Logout", callback_data="logout")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    query = update.callback_query
    if query:
        # Periksa apakah pesan atau markup berbeda sebelum mengedit
        if query.message.text != menu_text or query.message.reply_markup != reply_markup:
            await query.edit_message_text(menu_text, reply_markup=reply_markup)
        else:
            await query.answer()
    elif update.message:
        await update.message.reply_text(menu_text, reply_markup=reply_markup)


async def main_menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user_tokens(update.effective_user.id):
        await update.message.reply_text("Anda belum login. Silakan /start.")
        return
    await show_main_menu(update, context)

# --- Handlers Fitur ---
async def check_balance_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Memeriksa pulsa...")
    tokens = get_user_tokens(query.from_user.id)
    if not tokens:
        await query.edit_message_text("Sesi berakhir. Silakan /start lagi.")
        return

    api_key = AuthInstance.api_key
    balance_data = get_balance(api_key, tokens["id_token"])

    if balance_data:
        balance = balance_data.get("remaining", "N/A")
        expired_at_ts = balance_data.get("expired_at")
        expired_at_str = datetime.fromtimestamp(expired_at_ts).strftime('%d %B %Y') if expired_at_ts else "N/A"
        response_text = f"Pulsa Anda saat ini:\n\n💰 *Rp {balance}*\n\n berlaku sampai *{expired_at_str}*."
    else:
        response_text = "Gagal mengambil informasi pulsa. Coba login ulang via /start."

    await query.edit_message_text(text=response_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Kembali", callback_data="main_menu")]]))

async def my_packages_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Mengambil daftar paket...")
    tokens = get_user_tokens(query.from_user.id)
    if not tokens:
        await query.edit_message_text("Sesi berakhir. Silakan /start lagi.")
        return

    api_key = AuthInstance.api_key
    profile_data = get_profile(api_key, tokens["access_token"], tokens["id_token"])

    if profile_data and 'profile' in profile_data and 'customer_packages' in profile_data['profile']:
        packages = profile_data['profile']['customer_packages']
        if not packages:
            response_text = "Anda tidak memiliki paket aktif saat ini."
        else:
            response_text = "*Paket Aktif Anda:*\n\n"
            for pkg in packages:
                response_text += f"▪️ *{pkg.get('name', 'N/A')}*\n"
                response_text += f"   - Sisa Kuota: {pkg.get('remaining_quota_str', 'N/A')}\n"
                response_text += f"   - Kedaluwarsa: {pkg.get('expiry_date_str', 'N/A')}\n\n"
    else:
        response_text = "Gagal mengambil informasi paket. Coba login ulang via /start."

    await query.edit_message_text(text=response_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Kembali", callback_data="main_menu")]]))

async def transaction_history_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Mengambil riwayat transaksi...")
    tokens = get_user_tokens(query.from_user.id)
    if not tokens:
        await query.edit_message_text("Sesi berakhir. Silakan /start lagi.")
        return

    api_key = AuthInstance.api_key
    history_data = get_transaction_history(api_key, tokens)

    if history_data and 'list' in history_data:
        transactions = history_data['list'][:5]
        if not transactions:
            response_text = "Tidak ada riwayat transaksi ditemukan."
        else:
            response_text = "*5 Transaksi Terakhir Anda:*\n\n"
            for trx in transactions:
                trx_date = datetime.fromtimestamp(trx.get('timestamp')).strftime('%d %b %Y, %H:%M') if trx.get('timestamp') else 'N/A'
                status = "✅ Berhasil" if trx.get('status') == 'SUCCESS' else "❌ Gagal"
                response_text += f"▪️ *{trx.get('title', 'N/A')}*\n"
                response_text += f"   - {trx.get('price', 'N/A')} | {trx_date}\n"
                response_text += f"   - Status: {status}\n\n"
    else:
        response_text = "Gagal mengambil riwayat transaksi. Coba login ulang via /start."

    await query.edit_message_text(text=response_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Kembali", callback_data="main_menu")]]))

async def logout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = load_user_db()
    if str(user_id) in db:
        del db[str(user_id)]
        save_user_db(db)
        await query.edit_message_text("Anda telah berhasil logout.")
    else:
        await query.edit_message_text("Anda tidak sedang login.")

async def back_to_main_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kembali ke menu utama."""
    query = update.callback_query
    await query.answer()
    await show_main_menu(update, context, message_text="Menu Utama:")


# --- Conversation Handler untuk Pembelian Paket ---
async def start_purchase_flow(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    try:
        with open("hot_data/hot.json", "r", encoding="utf-8") as f:
            hot_packages = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        await query.edit_message_text("Gagal memuat daftar paket. Coba lagi nanti.")
        return ConversationHandler.END

    context.user_data['hot_packages'] = hot_packages
    keyboard = []
    for idx, pkg in enumerate(hot_packages):
        label = f"{pkg['family_name']} - {pkg['option_name']}"
        keyboard.append([InlineKeyboardButton(label, callback_data=f"pkg_{idx}")])
    keyboard.append([InlineKeyboardButton("⬅️ Batal", callback_data="cancel_purchase")])

    await query.edit_message_text("Silakan pilih paket yang ingin dibeli:", reply_markup=InlineKeyboardMarkup(keyboard))
    return SELECTING_PACKAGE

async def select_package_for_purchase(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    choice_idx = int(query.data.split("_")[1])
    selected_pkg_info = context.user_data['hot_packages'][choice_idx]
    context.user_data['selected_pkg'] = selected_pkg_info

    tokens = get_user_tokens(query.from_user.id)
    if not tokens:
        await query.edit_message_text("Sesi berakhir. Silakan /start lagi.")
        return ConversationHandler.END

    await query.edit_message_text("Mengambil detail paket...")

    api_key = AuthInstance.api_key
    # (Logika untuk mendapatkan detail paket tetap sama)
    pkg_details = get_package_details(api_key, tokens, selected_pkg_info["family_code"], selected_pkg_info["variant_code"], selected_pkg_info["order"])

    if not pkg_details:
        await query.edit_message_text("Gagal mengambil detail akhir paket.")
        return ConversationHandler.END

    context.user_data['final_pkg_details'] = pkg_details
    price = pkg_details.get("package_option", {}).get("price", "N/A")
    name = pkg_details.get("package_option", {}).get("name", "N/A")

    confirmation_text = f"Anda akan membeli:\n\n*Paket:* {name}\n*Harga:* Rp {price}\n\nLanjutkan pembelian dengan pulsa?"
    keyboard = [
        [InlineKeyboardButton("✅ Ya, Beli Sekarang", callback_data="confirm_purchase")],
        [InlineKeyboardButton("❌ Batal", callback_data="cancel_purchase")],
    ]
    await query.edit_message_text(confirmation_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    return CONFIRMING_PURCHASE

async def execute_purchase(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Memproses pembelian...")

    tokens = get_user_tokens(query.from_user.id)
    pkg_details = context.user_data.get('final_pkg_details')
    if not tokens or not pkg_details:
        await query.edit_message_text("Terjadi kesalahan. Silakan mulai lagi.")
        return ConversationHandler.END

    payment_item = PaymentItem(
        item_code=pkg_details["package_option"]["package_option_code"],
        product_type="",
        item_price=pkg_details["package_option"]["price"],
        item_name=pkg_details["package_option"]["name"],
        tax=0,
        token_confirmation=pkg_details["token_confirmation"],
    )

    api_key = AuthInstance.api_key
    result = settlement_balance(api_key, tokens, [payment_item], "BUY_PACKAGE", False)

    if result and result.get("status") == "SUCCESS":
        await query.edit_message_text("✅ Pembelian Berhasil!")
    else:
        error_msg = result.get("error", {}).get("message", "Alasan tidak diketahui.")
        await query.edit_message_text(f"❌ Pembelian Gagal.\n\n*Alasan:* {error_msg}", parse_mode="Markdown")

    await show_main_menu(update, context, "Anda dapat memilih menu lain:")
    return ConversationHandler.END

async def cancel_purchase_flow(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await show_main_menu(update, context, "Pembelian dibatalkan.")
    return ConversationHandler.END

# --- Handlers Alur Login ---
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    welcome_text = (
        "Selamat datang di Bot Layanan Seluler!\n\n"
        "**Tujuan Bot:**\n"
        "Bot ini membantu Anda mengakses informasi akun dan membeli paket.\n\n"
        "**PERINGATAN KEAMANAN & RISIKO:**\n"
        "1. Bot ini adalah klien tidak resmi dan menyimpan data sesi Anda.\n"
        "2. **Risiko:** Jika server bot ini diretas, data sesi Anda bisa dicuri.\n"
        "3. **Tanggung Jawab:** Anda bertanggung jawab penuh atas semua tindakan yang dilakukan melalui bot ini.\n"
        "4. **Jangan gunakan bot ini di lingkungan yang tidak tepercaya.**\n\n"
        "Tekan 'Login' hanya jika Anda memahami dan menerima risiko ini."
    )
    keyboard = [[InlineKeyboardButton("🔐 Login (Saya Menerima Risiko)", callback_data="login_start")]]
    await update.message.reply_text(welcome_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def start_login_flow(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # (Implementasi sama seperti sebelumnya)
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(text="Silakan kirim nomor telepon Anda dengan format `62...`", parse_mode='Markdown')
    return WAITING_PHONE

async def handle_phone_number(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # (Implementasi sama seperti sebelumnya)
    phone_number = update.message.text
    if not (phone_number.startswith("62") and phone_number.isdigit()):
        await update.message.reply_text("Format nomor telepon salah. Harap gunakan format `62...`.", parse_mode='Markdown')
        return WAITING_PHONE
    await update.message.reply_text(f"Meminta OTP untuk {phone_number}...")
    subscriber_id = get_otp(phone_number)
    if subscriber_id:
        context.user_data['phone_number'] = phone_number
        await update.message.reply_text("OTP telah dikirim. Silakan masukkan kode 6 digit.")
        return WAITING_OTP
    else:
        await update.message.reply_text("Gagal meminta OTP. Nomor mungkin tidak terdaftar.")
        return ConversationHandler.END

async def handle_otp(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # (Implementasi sama seperti sebelumnya)
    otp_code = update.message.text
    phone_number = context.user_data.get('phone_number')
    if not (otp_code.isdigit() and len(otp_code) == 6):
        await update.message.reply_text("Format OTP salah. Harap masukkan 6 digit angka.")
        return WAITING_OTP
    await update.message.reply_text("Memverifikasi OTP...")
    api_key = AuthInstance.api_key
    auth_data = submit_otp(api_key, "SMS", phone_number, otp_code)
    if auth_data and "refresh_token" in auth_data:
        user_id = update.effective_user.id
        db = load_user_db()
        db[str(user_id)] = {"phone_number": phone_number, "tokens": auth_data}
        save_user_db(db)
        await update.message.reply_text("✅ Login berhasil!")
        await show_main_menu(update, context)
        return ConversationHandler.END
    else:
        await update.message.reply_text("❌ OTP salah atau terjadi kesalahan. Silakan coba proses login lagi.")
        return ConversationHandler.END

async def cancel_flow(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Proses login dibatalkan.")
    return ConversationHandler.END

# --- Fungsi Utama ---
def main() -> None:
    logger.info("Memulai bot...")
    from dotenv import load_dotenv
    load_dotenv()
    if not (os.getenv("BASE_API_URL") and os.getenv("BASE_CIAM_URL")):
        logger.error("Variabel .env tidak diatur!")
        return
    AuthInstance

    application = Application.builder().token(TOKEN).build()

    # ... (Handlers Konversasi tetap sama) ...
    login_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_login_flow, pattern='^login_start$')],
        states={
            WAITING_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_phone_number)],
            WAITING_OTP: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_otp)],
        },
        fallbacks=[CommandHandler('batal', cancel_flow)],
    )
    purchase_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_purchase_flow, pattern='^purchase_start$')],
        states={
            SELECTING_PACKAGE: [CallbackQueryHandler(select_package_for_purchase, pattern='^pkg_')],
            CONFIRMING_PURCHASE: [CallbackQueryHandler(execute_purchase, pattern='^confirm_purchase$')],
        },
        fallbacks=[CallbackQueryHandler(cancel_purchase_flow, pattern='^cancel_purchase$')],
    )

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("menu", main_menu_command))
    application.add_handler(login_conv_handler)
    application.add_handler(purchase_conv_handler)

    # Handlers untuk fitur-fitur menu
    application.add_handler(CallbackQueryHandler(check_balance_handler, pattern='^check_balance$'))
    application.add_handler(CallbackQueryHandler(my_packages_handler, pattern='^my_packages$'))
    application.add_handler(CallbackQueryHandler(transaction_history_handler, pattern='^transaction_history$'))
    application.add_handler(CallbackQueryHandler(logout_handler, pattern='^logout$'))
    application.add_handler(CallbackQueryHandler(back_to_main_menu_handler, pattern='^main_menu$'))

    logger.info("Bot sedang berjalan...")
    application.run_polling()

if __name__ == "__main__":
    main()
