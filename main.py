
import os
import sqlite3
import random
import telebot
from telebot import types

# =========================
# SOZLAMALAR
# =========================

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 7320213682

if not TOKEN:
    raise ValueError("BOT_TOKEN kiritilmagan!")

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
CREATE TABLE IF NOT EXISTS gifts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS user_gifts (
    user_id INTEGER,
    gift_id INTEGER,
    quantity INTEGER DEFAULT 0,
    PRIMARY KEY(user_id, gift_id)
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


# =========================
# YORDAMCHI FUNKSIYALAR
# =========================

def register_user(user):
    cursor.execute("""
    INSERT OR IGNORE INTO users
    (user_id, username, first_name, bon)
    VALUES (?, ?, ?, 0)
    """, (
        user.id,
        user.username or "",
        user.first_name or ""
    ))

    cursor.execute("""
    UPDATE users
    SET username=?, first_name=?
    WHERE user_id=?
    """, (
        user.username or "",
        user.first_name or "",
        user.id
    ))

    db.commit()


def is_owner(user_id):
    return user_id == OWNER_ID


def get_balance(user_id):
    cursor.execute(
        "SELECT bon FROM users WHERE user_id=?",
        (user_id,)
    )
    result = cursor.fetchone()
    return result[0] if result else 0


def main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row("👤 Profil", "💰 BON balans")
    markup.row("🎁 Sovg'alarim", "🏆 Reyting")

    if is_owner(user_id):
        markup.row("👑 Egalar paneli")

    return markup


def owner_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row("👥 O'yinchilar soni")
    markup.row("➕ BON qo'shish", "➖ BON ayirish")
    markup.row("🎁 Sovg'alar boshqaruvi")
    markup.row("📢 Xabar yuborish")
    markup.row("🏆 Reyting")
    markup.row("⬅️ Asosiy menyu")

    return markup


def gift_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row("➕ Sovg'a yaratish")
    markup.row("📦 Sovg'alar ro'yxati")
    markup.row("👤 Sovg'a berish")
    markup.row("🗑 Sovg'ani o'chirish")
    markup.row("⬅️ Egalar paneli")

    return markup


# =========================
# START
# =========================

@bot.message_handler(commands=["start"])
def start(message):
    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        "🎡 BON BOTGA XUSH KELIBSIZ!\n\n"
        "👤 Profilingizni ko'ring.\n"
        "💰 BON balansingizni tekshiring.\n"
        "🎁 Sovg'alaringizni ko'ring.",
        reply_markup=main_menu(message.from_user.id)
    )


# =========================
# PROFIL
# =========================

@bot.message_handler(func=lambda m: m.text == "👤 Profil")
def profile(message):
    register_user(message.from_user)

    bon = get_balance(message.from_user.id)

    cursor.execute("""
    SELECT SUM(quantity)
    FROM user_gifts
    WHERE user_id=?
    """, (message.from_user.id,))

    result = cursor.fetchone()
    gifts_count = result[0] or 0

    bot.send_message(
        message.chat.id,
        f"👤 PROFIL\n\n"
        f"Ism: {message.from_user.first_name}\n"
        f"ID: {message.from_user.id}\n"
        f"🎁 Sovg'alar: {gifts_count}\n"
        f"💰 BON: {bon:,}"
    )


# =========================
# BON BALANS
# =========================

@bot.message_handler(func=lambda m: m.text == "💰 BON balans")
def balance(message):
    register_user(message.from_user)

    bot.send_message(
        message.chat.id,
        f"💰 Sizning balansingiz: "
        f"{get_balance(message.from_user.id):,} BON"
    )


# =========================
# SOVG'ALARIM
# =========================

@bot.message_handler(func=lambda m: m.text == "🎁 Sovg'alarim")
def my_gifts(message):
    register_user(message.from_user)

    cursor.execute("""
    SELECT gifts.name, user_gifts.quantity,
           gifts.description
    FROM user_gifts
    JOIN gifts ON gifts.id=user_gifts.gift_id
    WHERE user_gifts.user_id=?
    AND user_gifts.quantity > 0
    """, (message.from_user.id,))

    gifts = cursor.fetchall()

    if not gifts:
        bot.send_message(
            message.chat.id,
            "🎁 Sizda hozircha sovg'alar yo'q."
        )
        return

    text = "🎁 SIZNING SOVG'ALARINGIZ\n\n"

    for name, quantity, description in gifts:
        text += f"🎁 {name}\n"
        text += f"📦 Miqdori: {quantity}\n"
        if description:
            text += f"ℹ️ {description}\n"
        text += "\n"

    bot.send_message(message.chat.id, text)


# =========================
# REYTING
# =========================

def show_rating(chat_id, viewer_id):
    cursor.execute("""
    SELECT first_name, bon
    FROM users
    ORDER BY bon DESC
    LIMIT 10
    """)

    users = cursor.fetchall()

    text = "🏆 TOP 10 O'YINCHILAR\n\n"

    for i, user in enumerate(users, 1):
        if is_owner(viewer_id):
            text += f"{i}. {user[0]} — {user[1]:,} BON\n"
        else:
            text += f"{i}. {user[0]}\n"

    bot.send_message(chat_id, text)


@bot.message_handler(func=lambda m: m.text == "🏆 Reyting")
def rating(message):
    show_rating(
        message.chat.id,
        message.from_user.id
    )


# =========================
# EGALAR PANELI
# =========================

@bot.message_handler(func=lambda m: m.text == "👑 Egalar paneli")
def owner_panel(message):
    if not is_owner(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "👑 EGALAR PANELI",
        reply_markup=owner_menu()
    )


# =========================
# O'YINCHILAR SONI
# =========================

@bot.message_handler(func=lambda m: m.text == "👥 O'yinchilar soni")
def players_count(message):
    if not is_owner(message.from_user.id):
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]

    bot.send_message(
        message.chat.id,
        f"👥 Jami o'yinchilar: {count}"
    )


# =========================
# BON QO'SHISH
# =========================

@bot.message_handler(func=lambda m: m.text == "➕ BON qo'shish")
def add_start(message):
    if not is_owner(message.from_user.id):
        return

    msg = bot.send_message(
        message.chat.id,
        "ID va BON miqdorini yuboring:\n\n"
        "123456789 1000"
    )
    bot.register_next_step_handler(msg, add_bon)


def add_bon(message):
    if not is_owner(message.from_user.id):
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
            bot.send_message(
                message.chat.id,
                "❌ Foydalanuvchi topilmadi."
            )
            return

        db.commit()

        bot.send_message(
            message.chat.id,
            f"✅ {amount:,} BON qo'shildi."
        )

        try:
            bot.send_message(
                user_id,
                f"💰 Sizga {amount:,} BON qo'shildi!"
            )
        except Exception:
            pass

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ Format noto'g'ri!"
        )


# =========================
# BON AYIRISH
# =========================

@bot.message_handler(func=lambda m: m.text == "➖ BON ayirish")
def subtract_start(message):
    if not is_owner(message.from_user.id):
        return

    msg = bot.send_message(
        message.chat.id,
        "ID va miqdorni yuboring:\n\n"
        "123456789 500"
    )
    bot.register_next_step_handler(msg, subtract_bon)


def subtract_bon(message):
    if not is_owner(message.from_user.id):
        return

    try:
        user_id, amount = map(int, message.text.split())

        if amount <= 0:
            raise ValueError

        cursor.execute("""
        UPDATE users
        SET bon=bon-?
        WHERE user_id=? AND bon>=?
        """, (amount, user_id, amount))

        if cursor.rowcount == 0:
            bot.send_message(
                message.chat.id,
                "❌ Foydalanuvchi topilmadi yoki BON yetarli emas."
            )
            return

        db.commit()

        bot.send_message(
            message.chat.id,
            f"✅ {amount:,} BON ayirildi."
        )

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ Format noto'g'ri!"
        )


# =========================
# SOVG'ALAR BOSHQARUVI
# =========================

@bot.message_handler(
    func=lambda m: m.text == "🎁 Sovg'alar boshqaruvi"
)
def gift_admin(message):
    if not is_owner(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "🎁 SOVG'ALAR BOSHQARUVI",
        reply_markup=gift_menu()
    )


# SOVG'A YARATISH

@bot.message_handler(
    func=lambda m: m.text == "➕ Sovg'a yaratish"
)
def create_gift_start(message):
    if not is_owner(message.from_user.id):
        return

    msg = bot.send_message(
        message.chat.id,
        "🎁 Yangi sovg'aning nomini yozing:"
    )
    bot.register_next_step_handler(msg, create_gift_name)


def create_gift_name(message):
    if not is_owner(message.from_user.id):
        return

    name = message.text.strip()

    if not name or len(name) > 60:
        bot.send_message(
            message.chat.id,
            "❌ Nom 1-60 belgi orasida bo'lsin."
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "ℹ️ Sovg'a haqida qisqacha ma'lumot yozing.\n"
        "Tavsif kerak bo'lmasa - belgisi yuboring."
    )

    bot.register_next_step_handler(
        msg,
        create_gift_description,
        name
    )


def create_gift_description(message, name):
    if not is_owner(message.from_user.id):
        return

    description = message.text.strip()

    if description == "-":
        description = ""

    cursor.execute(
        "INSERT INTO gifts (name, description) VALUES (?, ?)",
        (name, description)
    )

    db.commit()

    gift_id = cursor.lastrowid

    bot.send_message(
        message.chat.id,
        f"✅ SOVG'A YARATILDI!\n\n"
        f"🆔 ID: {gift_id}\n"
        f"🎁 Nomi: {name}\n"
        f"ℹ️ Tavsif: {description or 'Yo‘q'}"
    )


# SOVG'ALAR RO'YXATI

@bot.message_handler(
    func=lambda m: m.text == "📦 Sovg'alar ro'yxati"
)
def gifts_list(message):
    if not is_owner(message.from_user.id):
        return

    cursor.execute(
        "SELECT id, name, description FROM gifts ORDER BY id"
    )

    gifts = cursor.fetchall()

    if not gifts:
        bot.send_message(
            message.chat.id,
            "📦 Hozircha sovg'alar yaratilmagan."
        )
        return

    text = "📦 SOVG'ALAR RO'YXATI\n\n"

    for gift_id, name, description in gifts:
        text += f"🆔 ID: {gift_id}\n"
        text += f"🎁 {name}\n"
        if description:
            text += f"ℹ️ {description}\n"
        text += "\n"

    bot.send_message(message.chat.id, text)


# SOVG'A BERISH

@bot.message_handler(
    func=lambda m: m.text == "👤 Sovg'a berish"
)
def give_gift_start(message):
    if not is_owner(message.from_user.id):
        return

    msg = bot.send_message(
        message.chat.id,
        "ID, sovg'a ID va miqdorini yuboring.\n\n"
        "Masalan:\n"
        "123456789 2 1\n\n"
        "Bu: 123456789 ID ga 2-ID sovg'adan 1 dona."
    )

    bot.register_next_step_handler(msg, give_gift)


def give_gift(message):
    if not is_owner(message.from_user.id):
        return

    try:
        user_id, gift_id, quantity = map(
            int, message.text.split()
        )

        if quantity <= 0:
            raise ValueError

        cursor.execute(
            "SELECT name FROM gifts WHERE id=?",
            (gift_id,)
        )
        gift = cursor.fetchone()

        if not gift:
            bot.send_message(
                message.chat.id,
                "❌ Bunday sovg'a mavjud emas."
            )
            return

        cursor.execute(
            "SELECT user_id FROM users WHERE user_id=?",
            (user_id,)
        )

        if not cursor.fetchone():
            bot.send_message(
                message.chat.id,
                "❌ Foydalanuvchi botda ro'yxatdan o'tmagan."
            )
            return

        cursor.execute("""
        INSERT INTO user_gifts (user_id, gift_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, gift_id)
        DO UPDATE SET quantity=quantity+excluded.quantity
        """, (user_id, gift_id, quantity))

        db.commit()

        bot.send_message(
            message.chat.id,
            f"✅ SOVG'A BERILDI!\n\n"
            f"👤 ID: {user_id}\n"
            f"🎁 {gift[0]}\n"
            f"📦 Miqdor: {quantity}"
        )

        try:
            bot.send_message(
                user_id,
                f"🎁 SIZGA SOVG'A BERILDI!\n\n"
                f"🎁 {gift[0]}\n"
                f"📦 Miqdor: {quantity}\n\n"
                f"Profilingizdan tekshiring."
            )
        except Exception:
            pass

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ Format noto'g'ri!"
        )


# SOVG'A O'CHIRISH

@bot.message_handler(
    func=lambda m: m.text == "🗑 Sovg'ani o'chirish"
)
def delete_gift_start(message):
    if not is_owner(message.from_user.id):
        return

    msg = bot.send_message(
        message.chat.id,
        "O'chirmoqchi bo'lgan sovg'a ID sini yuboring:"
    )

    bot.register_next_step_handler(msg, delete_gift)


def delete_gift(message):
    if not is_owner(message.from_user.id):
        return

    try:
        gift_id = int(message.text)

        cursor.execute(
            "DELETE FROM gifts WHERE id=?",
            (gift_id,)
        )

        if cursor.rowcount == 0:
            bot.send_message(
                message.chat.id,
                "❌ Sovg'a topilmadi."
            )
            return

        cursor.execute(
            "DELETE FROM user_gifts WHERE gift_id=?",
            (gift_id,)
        )

        db.commit()

        bot.send_message(
            message.chat.id,
            "🗑 Sovg'a o'chirildi."
        )

    except Exception:
        bot.send_message(
            message.chat.id,
            "❌ ID noto'g'ri."
        )


# =========================
# BARCHAGA XABAR
# =========================

@bot.message_handler(
    func=lambda m: m.text == "📢 Xabar yuborish"
)
def broadcast_start(message):
    if not is_owner(message.from_user.id):
        return

    msg = bot.send_message(
        message.chat.id,
        "📢 Yuboriladigan xabarni yozing:"
    )

    bot.register_next_step_handler(msg, broadcast)


def broadcast(message):
    if not is_owner(message.from_user.id):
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
        f"✅ {sent} ta foydalanuvchiga xabar yuborildi."
    )


# =========================
# MENYU ORQAGA
# =========================

@bot.message_handler(
    func=lambda m: m.text == "⬅️ Egalar paneli"
)
def back_owner(message):
    if not is_owner(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "👑 Egalar paneli",
        reply_markup=owner_menu()
    )


@bot.message_handler(
    func=lambda m: m.text == "⬅️ Asosiy menyu"
)
def back_main(message):
    bot.send_message(
        message.chat.id,
        "🏠 Asosiy menyu",
        reply_markup=main_menu(message.from_user.id)
    )


# =========================
# SHISHA O'YINI
# =========================

@bot.message_handler(commands=["join"])
def join_game(message):
    register_user(message.from_user)

    cursor.execute("""
    INSERT OR IGNORE INTO players
    (chat_id, user_id, username)
    VALUES (?, ?, ?)
    """, (
        message.chat.id,
        message.from_user.id,
        message.from_user.first_name
    ))

    db.commit()

    if cursor.rowcount == 0:
        bot.reply_to(message, "Siz allaqachon o'yindasiz!")
    else:
        bot.reply_to(
            message,
            f"🎡 {message.from_user.first_name} o'yinga qo'shildi!"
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

    text = "🎡 O'YINCHILAR\n\n"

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
            "❌ Kamida 2 ta o'yinchi kerak!"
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
    if message.chat.type != "private":
        cursor.execute(
            "DELETE FROM players WHERE chat_id=?",
            (message.chat.id,)
        )
        db.commit()

        bot.reply_to(
            message,
            "🎡 YANGI O'YIN BOSHLANDI!\n\n"
            "Qo'shilish uchun /join yozing."
        )
    else:
        bot.reply_to(
            message,
            "Bu buyruq guruhda ishlaydi."
        )


# =========================
# ISHGA TUSHIRISH
# =========================

print("BOT ISHGA TUSHDI!")

bot.infinity_polling()

    
