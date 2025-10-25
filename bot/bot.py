import os
import hmac
import hashlib
import base64
from urllib.parse import urlencode
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
SECRET = os.getenv("SECRET", "super_secret_key_12345")
BASE_URL = os.getenv("BASE_URL", "https://crypto-miner-web.onrender.com")

if not TOKEN:
    raise RuntimeError("Env TOKEN is required")

def sign_payload(uid: int, name: str) -> str:
    msg = f"uid={uid}&name={name}".encode()
    sig = hmac.new(SECRET.encode(), msg, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(sig).decode().rstrip("=")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id
    name = user.first_name or "player"

    query = {"uid": uid, "name": name, "sig": sign_payload(uid, name)}
    webapp_url = f"{BASE_URL}/?{urlencode(query)}"

    keyboard = [[InlineKeyboardButton("🎮 Играть в Crypto Miner", web_app=WebAppInfo(url=webapp_url))]]
    await update.message.reply_text(
        "Привет! Запускай игру прямо в Telegram 👇",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()