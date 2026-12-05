
import os
import random
import threading
import telebot
from telebot import types

# =========================
# SOZLAMALAR
# =========================

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = 7320213682

if not TOKEN:
    raise ValueError("BOT_TOKEN topilmadi! Hostingda BOT_TOKEN ni sozlang.")

bot = telebot.TeleBot(TOKEN)

mafia_games = {}
lock = threading.RLock()


# =========================
# YORDAMCHI FUNKSIYALAR
# =========================

def alive_players(game):
    return {
        uid: player
        for uid, player in game["players"].items()
        if player["alive"]
    }


def player_count(game):
    return len(alive_players(game))


def get_name(user):
    return user.first_name or user.username or str(user.id)


def cancel_game(chat_id, reason):
    game = mafia_games.get(chat_id)
    if not game:
        return

    game["status"] = "finished"
    bot.send_message(chat_id, f"❌ O‘yin bekor qilindi.\n{reason}")


def check_winner(chat_id):
    game = mafia_games.get(chat_id)
    if not game or game["status"] == "finished":
        return True

    alive = alive_players(game)
    mafia_count = sum(
        1 for p in alive.values() if p["role"] == "mafia"
    )
    other_count = len(alive) - mafia_count

    if mafia_count == 0:
        game["status"] = "finished"
        bot.send_message(
            chat_id,
            "🏆 **TINCH AHOLI G‘ALABA QOZONDI!**\n"
            "Barcha mafiyalar topildi!",
            parse_mode="Markdown"
        )
        return True

    if mafia_count >= other_count:
        game["status"] = "finished"
        bot.send_message(
            chat_id,
            "🔪 **MAFIYA G‘ALABA QOZONDI!**\n"
            "Mafiya shaharni egalladi!",
            parse_mode="Markdown"
        )
        return True

    return False


def show_players(chat_id):
    game = mafia_games.get(chat_id)
    if not game:
        return

    names = [
        f"• {p['name']}"
        for p in game["players"].values()
    ]

    text = "👥 **O‘YINCHILAR:**\n\n"
    text += "\n".join(names) if names else "Hozircha hech kim yo‘q."
    text += f"\n\nJami: {len(names)}"

    bot.send_message(chat_id, text, parse_mode="Markdown")


# =========================
# START VA MENYU
# =========================

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "🎭 **MAFIYA BOTIGA XUSH KELIBSIZ!**\n\n"
        "O‘yinda qatnashish uchun botni ishga tushirib qo‘ying.\n"
        "O‘yin guruhda o‘tkaziladi.\n\n"
        "Guruhda /mafiya buyrug‘ini yozing.",
        parse_mode="Markdown"
    )


# =========================
# GURUHDA O‘YIN OCHISH
# =========================

def lobby_keyboard(chat_id):
    markup = types.InlineKeyboardMarkup(row_width=2)

    markup.add(
        types.InlineKeyboardButton(
            "👥 Qo‘shilish",
            callback_data=f"mj:{chat_id}"
        ),
        types.InlineKeyboardButton(
            "▶️ START",
            callback_data=f"ms:{chat_id}"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "📋 O‘yinchilar",
            callback_data=f"ml:{chat_id}"
        )
    )

    return markup


@bot.message_handler(commands=["mafiya"])
def create_game(message):
    chat_id = message.chat.id

    if message.chat.type not in ["group", "supergroup"]:
        bot.reply_to(
            message,
            "❌ Mafiya faqat guruhda o‘ynaladi."
        )
        return

    with lock:
        old_game = mafia_games.get(chat_id)

        if old_game and old_game["status"] != "finished":
            bot.reply_to(
                message,
                "⚠️ Bu guruhda o‘yin allaqachon mavjud."
            )
            return

        mafia_games[chat_id] = {
            "status": "waiting",
            "players": {},
            "night_actions": {},
            "votes": {},
            "round": 0
        }

    bot.send_message(
        chat_id,
        "🎭 **MAFIYA O‘YINI**\n\n"
        "👥 O‘yinga qo‘shilish uchun tugmani bosing.\n"
        "▶️ START tugmasini guruhdagi istalgan odam bosishi mumkin.\n\n"
        "⏳ START bosilgach, 30 soniya kutamiz.\n"
        "❗ Kamida 3 kishi bo‘lmasa, o‘yin bekor qilinadi.",
        reply_markup=lobby_keyboard(chat_id),
        parse_mode="Markdown"
    )


# =========================
# O‘YINGA QO‘SHILISH
# =========================

@bot.callback_query_handler(
    func=lambda c: c.data.startswith("mj:")
)
def join_game(call):
    chat_id = int(call.data.split(":")[1])
    game = mafia_games.get(chat_id)

    if not game or game["status"] not in ["waiting", "countdown"]:
        bot.answer_callback_query(
            call.id,
            "O‘yinga qo‘shilish yopilgan!"
        )
        return

    user = call.from_user

    if user.id in game["players"]:
        bot.answer_callback_query(
            call.id,
            "Siz allaqachon o‘yindasiz!"
        )
        return

    game["players"][user.id] = {
        "name": get_name(user),
        "role": None,
        "alive": True
    }

    bot.answer_callback_query(
        call.id,
        "O‘yinga qo‘shildingiz! 🎭"
    )

    bot.send_message(
        chat_id,
        f"👤 {get_name(user)} o‘yinga qo‘shildi!\n"
        f"👥 O‘yinchilar: {len(game['players'])}"
    )


@bot.callback_query_handler(
    func=lambda c: c.data.startswith("ml:")
)
def list_players(call):
    chat_id = int(call.data.split(":")[1])
    game = mafia_games.get(chat_id)

    if not game:
        bot.answer_callback_query(call.id, "O‘yin topilmadi.")
        return

    names = "\n".join(
        f"• {p['name']}"
        for p in game["players"].values()
    )

    bot.answer_callback_query(call.id, "Ro‘yxat yuborildi.")

    bot.send_message(
        chat_id,
        "👥 **O‘YINCHILAR:**\n\n" +
        (names or "Hozircha hech kim yo‘q."),
        parse_mode="Markdown"
    )


# =========================
# START BOSILISHI
# =========================

@bot.callback_query_handler(
    func=lambda c: c.data.startswith("ms:")
)
def start_countdown(call):
    chat_id = int(call.data.split(":")[1])
    game = mafia_games.get(chat_id)

    if not game or game["status"] != "waiting":
        bot.answer_callback_query(
            call.id,
            "START bosilgan yoki o‘yin mavjud emas!"
        )
        return

    game["status"] = "countdown"

    bot.answer_callback_query(
        call.id,
        "30 soniyalik sanoq boshlandi!"
    )

    bot.send_message(
        chat_id,
        "▶️ **START BOSILDI!**\n\n"
        "⏳ 30 soniya vaqt berildi.\n"
        "Shu vaqt ichida o‘yinchilar qo‘shilishi mumkin.\n"
        "Vaqt tugagach, kamida 3 kishi bo‘lsa o‘yin boshlanadi.",
        parse_mode="Markdown"
    )

    timer = threading.Timer(
        30,
        begin_game,
        args=[chat_id]
    )
    timer.daemon = True
    timer.start()


# =========================
# ROLLARNI BERISH
# =========================

def begin_game(chat_id):
    game = mafia_games.get(chat_id)

    if not game or game["status"] != "countdown":
        return

    players = list(game["players"].items())

    if len(players) < 3:
        cancel_game(
            chat_id,
            "30 soniyada kamida 3 kishi yig‘ilmadi."
        )
        return

    random.shuffle(players)

    roles = ["mafia"]

    if len(players) >= 3:
        roles.append("doctor")

    if len(players) >= 5:
        roles.append("detective")

    while len(roles) < len(players):
        roles.append("citizen")

    random.shuffle(roles)

    for (uid, player), role in zip(players, roles):
        player["role"] = role
        player["alive"] = True

    # Rollarni shaxsiy chatga yuborish
    try:
        for uid, player in players:
            role = player["role"]

            role_names = {
                "mafia": "🔪 MAFIYA",
                "doctor": "🩺 DOKTOR",
                "detective": "🕵️ KOMISSAR",
                "citizen": "👨‍🌾 TINCH AHOLI"
            }

            bot.send_message(
                uid,
                "🎭 **SIZNING ROLINGIZ:**\n\n"
                f"{role_names[role]}\n\n"
                "O‘yin guruhda davom etadi.",
                parse_mode="Markdown"
            )

    except Exception:
        game["status"] = "finished"
        bot.send_message(
            chat_id,
            "❌ O‘yin boshlanmadi!\n\n"
            "Sabab: ayrim o‘yinchilarga shaxsiy xabar yuborilmadi.\n"
            "Hamma o‘yinchi avval botga /start yozishi kerak."
        )
        return

    game["status"] = "playing"

    bot.send_message(
        chat_id,
        f"🎭 **O‘YIN BOSHLANDI!**\n\n"
        f"👥 O‘yinchilar: {len(players)}\n"
        "🔒 Rollar shaxsiy xabarda yuborildi.\n\n"
        "🌙 Birinchi tun boshlandi!",
        parse_mode="Markdown"
    )

    start_night(chat_id)


# =========================
# TUN BOSQICHI
# =========================

def start_night(chat_id):
    game = mafia_games.get(chat_id)

    if not game or game["status"] != "playing":
        return

    if check_winner(chat_id):
        return

    game["round"] += 1
    game["phase"] = "night"
    game["night_actions"] = {}

    alive = alive_players(game)

    bot.send_message(
        chat_id,
        f"🌙 **{game['round']}-TUN BOSHLANDI!**\n\n"
        "Har bir rol o‘z vazifasini shaxsiy chatda bajaradi.",
        parse_mode="Markdown"
    )

    for uid, player in alive.items():
        role = player["role"]

        if role not in ["mafia", "doctor", "detective"]:
            continue

        markup = types.InlineKeyboardMarkup(row_width=2)

        for target_id, target in alive.items():
            if target_id == uid:
                continue

            markup.add(
                types.InlineKeyboardButton(
                    target["name"],
                    callback_data=f"na:{chat_id}:{target_id}"
                )
            )

        instructions = {
            "mafia": "🔪 Kimni o‘yindan chiqarishni tanlang:",
            "doctor": "🩺 Kimni himoya qilmoqchisiz?",
            "detective": "🕵️ Kimni tekshirmoqchisiz?"
        }

        try:
            bot.send_message(
                uid,
                instructions[role],
                reply_markup=markup
            )
        except Exception:
            pass

    timer = threading.Timer(
        45,
        resolve_night,
        args=[chat_id]
    )
    timer.daemon = True
    timer.start()


@bot.callback_query_handler(
    func=lambda c: c.data.startswith("na:")
)
def night_action(call):
    parts = call.data.split(":")
    chat_id = int(parts[1])
    target_id = int(parts[2])

    game = mafia_games.get(chat_id)

    if not game or game.get("phase") != "night":
        bot.answer_callback_query(
            call.id,
            "Tun tugagan!"
        )
        return

    uid = call.from_user.id
    player = game["players"].get(uid)

    if not player or not player["alive"]:
        bot.answer_callback_query(
            call.id,
            "Siz o‘yinda faol emassiz!"
        )
        return

    if player["role"] not in ["mafia", "doctor", "detective"]:
        bot.answer_callback_query(
            call.id,
            "Sizda tungi vazifa yo‘q."
        )
        return

    target = game["players"].get(target_id)

    if not target or not target["alive"] or target_id == uid:
        bot.answer_callback_query(
            call.id,
            "Bu o‘yinchini tanlab bo‘lmaydi."
        )
        return

    game["night_actions"][player["role"]] = target_id

    bot.answer_callback_query(
        call.id,
        "Tanlovingiz qabul qilindi! ✅"
    )

    bot.send_message(
        uid,
        "✅ Tanlovingiz qabul qilindi. Kuting."
    )


# =========================
# TUN NATIJASI
# =========================

def resolve_night(chat_id):
    game = mafia_games.get(chat_id)

    if not game or game.get("phase") != "night":
        return

    actions = game["night_actions"]

    victim_id = actions.get("mafia")
    protected_id = actions.get("doctor")
    detective_id = actions.get("detective")

    if detective_id:
        detective = game["players"].get(
            next(
                (
                    uid for uid, p in game["players"].items()
                    if p["role"] == "detective" and p["alive"]
                ),
                None
            )
        )

        target = game["players"].get(detective_id)

        if detective and target:
            # Komissar natijasi unga shaxsiy yuboriladi
            detective_uid = next(
                uid for uid, p in game["players"].items()
                if p["role"] == "detective" and p["alive"]
            )

            result = (
                "🔪 Bu o‘yinchi MAFIYA!"
                if target["role"] == "mafia"
                else "✅ Bu o‘yinchi MAFIYA EMAS."
            )

            try:
                bot.send_message(detective_uid, result)
            except Exception:
                pass

    if victim_id and victim_id != protected_id:
        victim = game["players"].get(victim_id)

        if victim and victim["alive"]:
            victim["alive"] = False

            bot.send_message(
                chat_id,
                f"🌅 Tong otdi!\n\n"
                f"❌ {victim['name']} o‘yindan chiqdi."
            )
    else:
        bot.send_message(
            chat_id,
            "🌅 Tong otdi!\n\n"
            "Bu tun hech kim o‘yindan chiqmadi."
        )

    if check_winner(chat_id):
        return

    start_day(chat_id)


# =========================
# KUNDUZGI OVOZ BERISH
# =========================

def start_day(chat_id):
    game = mafia_games.get(chat_id)

    if not game or game["status"] != "playing":
        return

    game["phase"] = "day"
    game["votes"] = {}

    alive = alive_players(game)

    markup = types.InlineKeyboardMarkup(row_width=2)

    for uid, player in alive.items():
        markup.add(
            types.InlineKeyboardButton(
                player["name"],
                callback_data=f"vote:{chat_id}:{uid}"
            )
        )

    bot.send_message(
        chat_id,
        "☀️ **KUN BOSHLANDI!**\n\n"
        "Gumondor o‘yinchini tanlang.\n"
        "Ovoz berish uchun tugmalardan foydalaning.",
        reply_markup=markup,
        parse_mode="Markdown"
    )

    timer = threading.Timer(
        60,
        resolve_votes,
        args=[chat_id]
    )
    timer.daemon = True
    timer.start()


@bot.callback_query_handler(
    func=lambda c: c.data.startswith("vote:")
)
def vote_player(call):
    parts = call.data.split(":")
    chat_id = int(parts[1])
    target_id = int(parts[2])

    game = mafia_games.get(chat_id)

    if not game or game.get("phase") != "day":
        bot.answer_callback_query(
            call.id,
            "Ovoz berish tugagan!"
        )
        return

    voter_id = call.from_user.id

    voter = game["players"].get(voter_id)
    target = game["players"].get(target_id)

    if not voter or not voter["alive"]:
        bot.answer_callback_query(
            call.id,
            "Siz ovoz bera olmaysiz!"
        )
        return

    if not target or not target["alive"]:
        bot.answer_callback_query(
            call.id,
            "Bu o‘yinchi faol emas!"
        )
        return

    game["votes"][voter_id] = target_id

    bot.answer_callback_query(
        call.id,
        "Ovozingiz qabul qilindi! ✅"
    )


# =========================
# OVOZ NATIJASI
# =========================

def resolve_votes(chat_id):
    game = mafia_games.get(chat_id)

    if not game or game.get("phase") != "day":
        return

    votes = game["votes"]

    if not votes:
        bot.send_message(
            chat_id,
            "🗳 Hech kim ovoz bermadi.\n"
            "Hech kim o‘yindan chiqarilmadi."
        )
        start_night(chat_id)
        return

    counts = {}

    for target_id in votes.values():
        counts[target_id] = counts.get(target_id, 0) + 1

    highest = max(counts.values())
    winners = [
        uid for uid, count in counts.items()
        if count == highest
    ]

    if len(winners) != 1:
        bot.send_message(
            chat_id,
            "🤝 Ovozlar teng bo‘ldi!\n"
            "Hech kim o‘yindan chiqarilmadi."
        )
    else:
        target_id = winners[0]
        target = game["players"].get(target_id)

        if target and target["alive"]:
            target["alive"] = False

            bot.send_message(
                chat_id,
                f"🗳 Ovoz berish yakunlandi!\n\n"
                f"❌ {target['name']} o‘yindan chiqarildi."
            )

    if check_winner(chat_id):
        return

    start_night(chat_id)


# =========================
# ADMIN PANELI
# =========================

@bot.message_handler(commands=["panel"])
def admin_panel(message):
    if message.chat.type != "private":
        return

    if message.from_user.id != OWNER_ID:
        bot.reply_to(message, "❌ Bu panel faqat admin uchun.")
        return

    active = sum(
        1 for game in mafia_games.values()
        if game["status"] != "finished"
    )

    bot.send_message(
        message.chat.id,
        "👑 **ADMIN PANEL**\n\n"
        f"🎮 Faol o‘yinlar: {active}\n"
        f"📋 Jami xonalar: {len(mafia_games)}\n\n"
        "Guruhdagi o‘yinni to‘xtatish uchun:\n"
        "/stopall",
        parse_mode="Markdown"
    )


@bot.message_handler(commands=["stopall"])
def stop_all(message):
    if message.chat.type != "private":
        return

    if message.from_user.id != OWNER_ID:
        bot.reply_to(message, "❌ Ruxsat yo‘q.")
        return

    stopped = 0

    for chat_id, game in list(mafia_games.items()):
        if game["status"] != "finished":
            game["status"] = "finished"
            stopped += 1

            try:
                bot.send_message(
                    chat_id,
                    "⛔ Admin barcha o‘yinlarni to‘xtatdi."
                )
            except Exception:
                pass

    bot.send_message(
        message.chat.id,
        f"✅ To‘xtatilgan o‘yinlar: {stopped}"
    )


# =========================
# BOTNI ISHGA TUSHIRISH
# =========================

print("MAFIYA BOT ISHGA TUSHDI!")

bot.infinity_polling(
    skip_pending=True,
    timeout=30,
    long_polling_timeout=30
)

    
