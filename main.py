

import os
import sqlite3
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")

bot = telebot.TeleBot(TOKEN)

db = sqlite3.connect("players.db", check_same_thread=False)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS players (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    bon INTEGER DEFAULT 100
)
""")
db.commit()

@bot.message_handler(commands=["start"])
def start(message):
    user = message.from_user

    cursor.execute(
        "INSERT OR IGNORE INTO players (user_id, username) VALUES (?, ?)",
        (user.id, user.first_name)
    )
    db.commit()

    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.row("👤 Profil", "💰 BON")
    keyboard.row("🎡 Shishani aylantirish")
    keyboard.row("🏆 Reyting", "🎁 Sovg'alar")

    bot.send_message(
        message.chat.id,
        f"Salom, {user.first_name}! 🎡\nSpin the Bottle botiga xush kelibsiz!",
        reply_markup=keyboard
    )

@bot.message_handler(func=lambda m: m.text == "👤 Profil")
def profile(message):
    cursor.execute(
        "SELECT bon FROM players WHERE user_id = ?",
        (message.from_user.id,)
    )
    result = cursor.fetchone()
    bot.send_message(message.chat.id, f"👤 Profil\n💰 BON: {result[0]}")

@bot.message_handler(func=lambda m: m.text == "💰 BON")
def balance(message):
    cursor.execute(
        "SELECT bon FROM players WHERE user_id = ?",
        (message.from_user.id,)
    )
    result = cursor.fetchone()
    bot.send_message(message.chat.id, f"💰 Balansingiz: {result[0]} BON")

@bot.message_handler(func=lambda m: m.text == "🎡 Shishani aylantirish")
def spin(message):
    bot.send_message(
        message.chat.id,
        "🎡 Shisha aylantirildi!\nO'yinni davom ettirish uchun do'stlaringizni taklif qiling."
    )

@bot.message_handler(func=lambda m: m.text == "🏆 Reyting")
def ranking(message):
    cursor.execute(
        "SELECT username, bon FROM players ORDER BY bon DESC LIMIT 10"
    )
    rows = cursor.fetchall()

    text = "🏆 TOP 10 O'YINCHI\n\n"
    for i, row in enumerate(rows, 1):
        text += f"{i}. {row[0]} — {row[1]} BON\n"

    bot.send_message(message.chat.id, text)

@bot.message_handler(func=lambda m: m.text == "🎁 Sovg'alar")
def gifts(message):
    bot.send_message(
        message.chat.id,
        "🎁 Sovg'alar bo'limi tez orada ishga tushadi!"
    )

print("Bot ishga tushdi!")
bot.infinity_polling()
