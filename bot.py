"""
Telegram Автоответчик Бот
"""

import telebot
import time
import logging
import os

# ─────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────

BOT_TOKEN = os.environ.get("BOT_TOKEN", "ВАШ_ТОКЕН_СЮДА")

MODE = "private"

AUTORESPONDER_ENABLED = True

ADMIN_IDS = [1220279924]

# ─────────────────────────────────────────
#  ОТВЕТЫ
# ─────────────────────────────────────────

KEYWORD_RESPONSES = {
    "привет": "Привет! 👋 Я сейчас недоступен, вернусь позже.",
    "hello": "Hi! I'm away right now. I'll reply soon.",
    "цена": "Цену уточни, пожалуйста, позже — я отвечу как смогу.",
    "когда": "Скоро освобожусь и напишу тебе!",
    "помощь": "Я получил твоё сообщение. Постараюсь помочь, как только вернусь!",
}

DEFAULT_RESPONSE = (
    "Привет! 🌙 Я сейчас не в сети, но увижу твоё сообщение и обязательно отвечу. "
    "Спасибо за терпение!"
)

REPLY_DELAY = 1.5
COOLDOWN_SECONDS = 300

# ─────────────────────────────────────────
#  КОД
# ─────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

bot = telebot.TeleBot(BOT_TOKEN)
last_replied: dict[int, float] = {}
stats_count = 0


def is_on_cooldown(user_id: int) -> bool:
    if COOLDOWN_SECONDS <= 0:
        return False
    last = last_replied.get(user_id, 0)
    return (time.time() - last) < COOLDOWN_SECONDS


def get_reply(text: str) -> str:
    text_lower = text.lower()
    for keyword, response in KEYWORD_RESPONSES.items():
        if keyword in text_lower:
            return response
    return DEFAULT_RESPONSE


def should_handle(message) -> bool:
    if MODE == "private" and message.chat.type != "private":
        return False
    if MODE == "group" and message.chat.type not in ("group", "supergroup"):
        return False
    return True


@bot.message_handler(commands=["start", "help"])
def cmd_help(message):
    if message.from_user.id not in ADMIN_IDS:
        return
    bot.reply_to(
        message,
        "🤖 *Автоответчик*\n\n"
        "/on — включить автоответы\n"
        "/off — выключить автоответы\n"
        "/status — текущий статус\n"
        "/stats — сколько ответов отправлено",
        parse_mode="Markdown",
    )


@bot.message_handler(commands=["on"])
def cmd_on(message):
    global AUTORESPONDER_ENABLED
    if message.from_user.id not in ADMIN_IDS:
        return
    AUTORESPONDER_ENABLED = True
    bot.reply_to(message, "✅ Автоответчик включён.")


@bot.message_handler(commands=["off"])
def cmd_off(message):
    global AUTORESPONDER_ENABLED
    if message.from_user.id not in ADMIN_IDS:
        return
    AUTORESPONDER_ENABLED = False
    bot.reply_to(message, "⛔ Автоответчик выключен.")


@bot.message_handler(commands=["status"])
def cmd_status(message):
    if message.from_user.id not in ADMIN_IDS:
        return
    state = "✅ включён" if AUTORESPONDER_ENABLED else "⛔ выключен"
    bot.reply_to(
        message,
        f"Автоответчик: {state}\n"
        f"Режим: {MODE}\n"
        f"Кулдаун: {COOLDOWN_SECONDS} сек.",
    )


@bot.message_handler(commands=["stats"])
def cmd_stats(message):
    if message.from_user.id not in ADMIN_IDS:
        return
    bot.reply_to(message, f"📊 Отправлено автоответов: {stats_count}")


@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_message(message):
    global stats_count

    if not AUTORESPONDER_ENABLED:
        return
    if not should_handle(message):
        return
    if message.from_user.id in ADMIN_IDS:
        return

    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name

    if is_on_cooldown(user_id):
        return

    reply_text = get_reply(message.text or "")
    time.sleep(REPLY_DELAY)

    try:
        bot.reply_to(message, reply_text)
        last_replied[user_id] = time.time()
        stats_count += 1
        log.info("Replied to %s (%s)", username, user_id)
    except Exception as e:
        log.error("Failed to send reply: %s", e)


if __name__ == "__main__":
    log.info("Bot starting…")
    print("🤖 Бот запущен!")
    bot.infinity_polling(timeout=30, long_polling_timeout=20)
