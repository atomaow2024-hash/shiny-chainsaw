
import os
import sqlite3
import random
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 7320213682

if not TOKEN:
    raise ValueError("BOT_TOKEN topilmadi!")

bot = telebot.TeleBot(TOKEN)

db = sqlite3.connect("bot.db", check_same_thread=False)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    bon INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS players (
    chat_id INTEGER,
    user_id INTEGER,
    username TEXT,
    PRIMARY KEY(chat_id, user_id)
)
""")

db.commit()


# USERNI RO'YXATGA OLISH
def register_user(user):
    cursor.execute("""
    INSERT OR IGNORE INTO users
    (user_id, username, first_name, bon)
    VALUES (?, ?, ?, 0)
    """, (user.id, user.username or "", user.first_name or ""))

    cursor.execute("""
    UPDATE users SET username=?, first_name=?
    WHERE user_id=?
    """, (user.username or "", user.first_name or "", user.id))

    db.commit()


# ASOSIY MENYU
def main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row("👤 Profil", "💰 BON balans")
    markup.row("🏆 Reyting")

    if user_id == OWNER_ID:
        markup.row("👑 Egalar paneli")

    return markup


# EGALAR PANELI
def owner_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row("👥 O'yinchilar soni", "🏆 Reyting")
    markup.row("➕ BON qo'shish", "➖ BON ayirish")
    markup.row("🎁 Sovg'a berish")
    markup.row("📢 Xabar yuborish")
    markup.row("⬅️ Asosiy menyu")

    return markup


# START
@bot.message_handler(commands=["start"])
def start(message):
    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        "🎡 Botga xush kelibsiz!\n\n"
        "👤 Profilingizni ko'ring.\n"
        "💰 BON balansingizni tekshiring.\n"
        "🏆 Reytingda qatnashing.",
        reply_markup=main_menu(message.from_user.id)
    )


# PROFIL
@bot.message_handler(func=lambda m: m.text == "👤 Profil")
def profile(message):
    register_user(message.from_user)

    cursor.execute(
        "SELECT bon FROM users WHERE user_id=?",
        (message.from_user.id,)
    )
    result = cursor.fetchone()

    bon = result[0] if result else 0

    bot.send_message(
        message.chat.id,
        f"👤 Profil\n\n"
        f"Ism: {message.from_user.first_name}\n"
        f"ID: {message.from_user.id}\n"
        f"BON: {bon:,}"
    )


# BALANS
@bot.message_handler(func=lambda m: m.text == "💰 BON balans")
def balance(message):
    register_user(message.from_user)

    cursor.execute(
        "SELECT bon FROM users WHERE user_id=?",
        (message.from_user.id,)
    )

    result = cursor.fetchone()
    bon = result[0] if result else 0

    bot.send_message(
        message.chat.id,
        f"💰 Sizning balansingiz: {bon:,} BON"
    )


# REYTING
def show_rating(chat_id):
    cursor.execute("""
    SELECT first_name, bon
    FROM users
    ORDER BY bon DESC
    LIMIT 10
    """)

    users = cursor.fetchall()

    text = "🏆 TOP 10 REYTING\n\n"

    for i, user in enumerate(users, 1):
        text += f"{i}. {user[0]} — {user[1]:,} BON\n"

    bot.send_message(chat_id, text)


@bot.message_handler(func=lambda m: m.text == "🏆 Reyting")
def rating(message):
    show_rating(message.chat.id)


# EGALAR PANELI
@bot.message_handler(func=lambda m: m.text == "👑 Egalar paneli")
def owner_panel(message):
    if message.from_user.id != OWNER_ID:
        return

    bot.send_message(
        message.chat.id,
        "👑 EGALAR PANELI",
        reply_markup=owner_menu()
    )


# O'YINCHILAR SONI
@bot.message_handler(func=lambda m: m.text == "👥 O'yinchilar soni")
def players_count(message):
    if message.from_user.id != OWNER_ID:
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]

    bot.send_message(
        message.chat.id,
        f"👥 Jami o'yinchilar: {count}"
    )


# BON QO'SHISH
@bot.message_handler(func=lambda m: m.text == "➕ BON qo'shish")
def add_bon_start(message):
    if message.from_user.id != OWNER_ID:
        return

    msg = bot.send_message(
        message.chat.id,
        "ID va miqdorni yuboring.\n\n"
        "Masalan:\n7320213682 1000"
    )
    bot.register_next_step_handler(msg, add_bon)


def add_bon(message):
    if message.from_user.id != OWNER_ID:
        return

    try:
        user_id, amount = map(int, message.text.split())

        if amount <= 0:
            raise ValueError

        cursor.execute(
            "UPDATE users SET bon=bon+? WHERE user_id=?",
            (amount, user_id)
        )

        if cursor.rowcount == 0:
            bot.send_message(message.chat.id, "❌ Foydalanuvchi topilmadi.")
        else:
            db.commit()
            bot.send_message(
                message.chat.id,
                f"✅ {user_id} ga {amount:,} BON qo'shildi."
            )

            try:
                bot.send_message(
                    user_id,
                    f"🎁 Hisobingizga {amount:,} BON qo'shildi!"
                )
            except Exception:
                pass

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ Xato format!\nMasalan: 123456789 1000"
        )


# BON AYIRISH
@bot.message_handler(func=lambda m: m.text == "➖ BON ayirish")
def subtract_start(message):
    if message.from_user.id != OWNER_ID:
        return

    msg = bot.send_message(
        message.chat.id,
        "ID va miqdorni yuboring.\n"
        "Masalan: 123456789 500"
    )

    bot.register_next_step_handler(msg, subtract_bon)


def subtract_bon(message):
    if message.from_user.id != OWNER_ID:
        return

    try:
        user_id, amount = map(int, message.text.split())

        if amount <= 0:
            raise ValueError

        cursor.execute(
            "UPDATE users SET bon=bon-? "
            "WHERE user_id=? AND bon>=?",
            (amount, user_id, amount)
        )

        if cursor.rowcount == 0:
            bot.send_message(
                message.chat.id,
                "❌ Foydalanuvchi topilmadi yoki BON yetarli emas."
            )
        else:
            db.commit()
            bot.send_message(
                message.chat.id,
                f"✅ {user_id} dan {amount:,} BON ayirildi."
            )

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ Xato format!"
        )


# SOVG'A
@bot.message_handler(func=lambda m: m.text == "🎁 Sovg'a berish")
def gift_start(message):
    if message.from_user.id != OWNER_ID:
        return

    msg = bot.send_message(
        message.chat.id,
        "🎁 Sovg'a uchun ID va BON miqdorini yuboring.\n"
        "Masalan: 123456789 1000"
    )

    bot.register_next_step_handler(msg, gift_bon)


def gift_bon(message):
    if message.from_user.id != OWNER_ID:
        return

    try:
        user_id, amount = map(int, message.text.split())

        if amount <= 0:
            raise ValueError

        cursor.execute(
            "UPDATE users SET bon=bon+? WHERE user_id=?",
            (amount, user_id)
        )

        if cursor.rowcount == 0:
            bot.send_message(message.chat.id, "❌ Foydalanuvchi topilmadi.")
        else:
            db.commit()

            bot.send_message(
                message.chat.id,
                f"🎁 {user_id} ga {amount:,} BON sovg'a qilindi!"
            )

            try:
                bot.send_message(
                    user_id,
                    f"🎁 Sizga {amount:,} BON sovg'a berildi!"
                )
            except Exception:
                pass

    except Exception:
        bot.send_message(message.chat.id, "❌ Ma'lumot noto'g'ri!")


# BARCHAGA XABAR
@bot.message_handler(func=lambda m: m.text == "📢 Xabar yuborish")
def broadcast_start(message):
    if message.from_user.id != OWNER_ID:
        return

    msg = bot.send_message(
        message.chat.id,
        "📢 Barcha foydalanuvchilarga yuboriladigan xabarni yozing."
    )

    bot.register_next_step_handler(msg, broadcast)


def broadcast(message):
    if message.from_user.id != OWNER_ID:
        return

    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()

    sent = 0

    for user in users:
        try:
            bot.send_message(user[0], message.text)
            sent += 1
        except Exception:
            pass

    bot.send_message(
        message.chat.id,
        f"✅ Xabar {sent} ta foydalanuvchiga yuborildi."
    )


# YANGI MENYU
@bot.message_handler(func=lambda m: m.text == "⬅️ Asosiy menyu")
def back_menu(message):
    bot.send_message(
        message.chat.id,
        "Asosiy menyu",
        reply_markup=main_menu(message.from_user.id)
    )


# SHISHA O'YINI
@bot.message_handler(commands=["join"])
def join_game(message):
    register_user(message.from_user)

    chat_id = message.chat.id
    user_id = message.from_user.id
    username = message.from_user.first_name

    cursor.execute("""
    INSERT OR IGNORE INTO players
    (chat_id, user_id, username)
    VALUES (?, ?, ?)
    """, (chat_id, user_id, username))

    db.commit()

    bot.reply_to(
        message,
        f"🎡 {username} o'yinga qo'shildi!"
    )


@bot.message_handler(commands=["players"])
def show_players(message):
    cursor.execute(
        "SELECT username FROM players WHERE chat_id=?",
        (message.chat.id,)
    )

    players = cursor.fetchall()

    if not players:
        bot.reply_to(message, "Hozircha o'yinchilar yo'q.")
        return

    text = "🎡 O'YINCHILAR:\n\n"

    for i, player in enumerate(players, 1):
        text += f"{i}. {player[0]}\n"

    bot.reply_to(message, text)


@bot.message_handler(commands=["spin"])
def spin(message):
    cursor.execute(
        "SELECT username FROM players WHERE chat_id=?",
        (message.chat.id,)
    )

    players = cursor.fetchall()

    if len(players) < 2:
        bot.reply_to(
            message,
            "❌ Shishani aylantirish uchun kamida 2 ta o'yinchi kerak!"
        )
        return

    winner = random.choice(players)

    bot.reply_to(
        message,
        f"🎡 SHISHA AYLANDI!\n\n"
        f"🔥 Tanlangan o'yinchi:\n"
        f"👤 {winner[0]}"
    )


@bot.message_handler(commands=["newgame"])
def new_game(message):
    cursor.execute(
        "DELETE FROM players WHERE chat_id=?",
        (message.chat.id,)
    )

    db.commit()

    bot.reply_to(
        message,
        "🎡 YANGI O'YIN BOSHLANDI!\n\n"
        "O'yinga qo'shilish uchun /join yozing."
    )


# BOTNI ISHGA TUSHIRISH
print("BOT ISHGA TUSHDI!")

# 🎰 BON SLOT

import random

@bot.message_handler(commands=["slot"])
def slot_menu(message):
    register_user(message.from_user)

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton(
            "🎰 AYLANtirish — 10 BON",
            callback_data="bon_slot"
        )
    )

    bot.send_message(
        message.chat.id,
        "🎰 BON SLOT\n\n"
        "🍒🍒🍒 — 100 BON\n"
        "⭐⭐⭐ — 200 BON\n"
        "💎💎💎 — 500 BON\n"
        "2 ta bir xil — 20 BON\n\n"
        "Aylantirish narxi: 10 BON",
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "bon_slot")
def play_slot(call):
    user_id = call.from_user.id

    register_user(call.from_user)

    cursor.execute(
        "SELECT bon FROM users WHERE user_id=?",
        (user_id,)
    )

    result = cursor.fetchone()
    balance = result[0] if result else 0

    if balance < 10:
        bot.answer_callback_query(
            call.id,
            "❌ Sizda 10 BON yetarli emas!",
            show_alert=True
        )
        return

    cursor.execute(
        "UPDATE users SET bon=bon-10 WHERE user_id=? AND bon>=10",
        (user_id,)
    )
    db.commit()

    symbols = ["🍒", "⭐", "💎", "🍋", "7️⃣"]

    a = random.choice(symbols)
    b = random.choice(symbols)
    c = random.choice(symbols)

    result_text = f"{a} | {b} | {c}"

    reward = 0

    if a == b == c:
        if a == "🍒":
            reward = 100
        elif a == "⭐":
            reward = 200
        elif a == "💎":
            reward = 500
        else:
            reward = 50

    elif a == b or a == c or b == c:
        reward = 20

    if reward > 0:
        cursor.execute(
            "UPDATE users SET bon=bon+? WHERE user_id=?",
            (reward, user_id)
        )
        db.commit()

    cursor.execute(
        "SELECT bon FROM users WHERE user_id=?",
        (user_id,)
    )

    new_balance = cursor.fetchone()[0]

    bot.answer_callback_query(call.id)

    bot.edit_message_text(
        f"🎰 BON SLOT\n\n"
        f"{result_text}\n\n"
        f"💰 Yutuq: {reward} BON\n"
        f"💳 Balans: {new_balance} BON",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=types.InlineKeyboardMarkup().add(
            types.InlineKeyboardButton(
                "🎰 YANA AYLANТIRISH",
                callback_data="bon_slot"
            )
        )
    )

bot.infinity_polling(skip_pending=True)
