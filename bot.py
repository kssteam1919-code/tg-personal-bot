import asyncio
import logging
import os
from itertools import cycle

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=os.getenv("LOG_LEVEL", "INFO"),
)
log = logging.getLogger(__name__)

MAIN_BOT_TOKEN = os.environ["MAIN_BOT_TOKEN"]
OWNER_CHAT_ID = int(os.environ["OWNER_CHAT_ID"])
WORKER_TOKENS = [
    token.strip()
    for token in os.getenv("WORKER_BOT_TOKENS", "").split(",")
    if token.strip()
]
MAX_MESSAGES = int(os.getenv("MAX_MESSAGES_PER_RUN", "500"))
SEND_INTERVAL = float(os.getenv("SEND_INTERVAL_SECONDS", "1"))
MESSAGE_TEXT = os.getenv("TEST_MESSAGE_TEXT", "Тестовое сообщение от моего бота.")

if not WORKER_TOKENS:
    raise RuntimeError("Добавь хотя бы один токен в WORKER_BOT_TOKENS")
if MAX_MESSAGES < 1 or MAX_MESSAGES > 500:
    raise RuntimeError("MAX_MESSAGES_PER_RUN должен быть от 1 до 500")
if SEND_INTERVAL < 1:
    raise RuntimeError("SEND_INTERVAL_SECONDS не должен быть меньше 1")

worker_bots = []
active_job: asyncio.Task | None = None


def is_owner(update: Update) -> bool:
    user = update.effective_user
    return bool(user and user.id == OWNER_CHAT_ID)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        return
    await update.effective_message.reply_text(
        "Привет! Это твой личный контроллер тестовых сообщений.\n"
        f"Подключено вспомогательных ботов: {len(worker_bots)}.\n"
        f"Можно отправить до {MAX_MESSAGES} сообщений за один запуск.\n"
        f"Интервал между сообщениями: {SEND_INTERVAL:g} секунда.\n\n"
        "Отправь число от 1 до "
        f"{MAX_MESSAGES}, чтобы начать отправку только в твой личный чат.\n"
        "Команда /stop остановит отправку в любой момент."
    )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global active_job
    if not is_owner(update):
        return
    if active_job and not active_job.done():
        active_job.cancel()
        active_job = None
        await update.effective_message.reply_text("Останавливаю отправку.")
    else:
        await update.effective_message.reply_text("Сейчас отправка не запущена.")


async def run_test(chat_id: int, count: int, app: Application) -> None:
    global active_job
    bot_cycle = cycle(worker_bots)
    sent = 0
    failed = 0
    try:
        for index in range(1, count + 1):
            bot = next(bot_cycle)
            try:
                await bot.send_message(
                    chat_id=chat_id,
                    text=f"{MESSAGE_TEXT} ({index}/{count})",
                )
                sent += 1
            except Exception:
                failed += 1
                log.exception("Worker bot failed to send message %s", index)
            if index < count:
                await asyncio.sleep(SEND_INTERVAL)
        await app.bot.send_message(
            chat_id=chat_id,
            text=f"Готово! Отправлено: {sent}; ошибок: {failed}.",
        )
    except asyncio.CancelledError:
        log.info("Test run cancelled")
        try:
            await app.bot.send_message(
                chat_id=chat_id,
                text=f"Отправка остановлена. Отправлено: {sent}; ошибок: {failed}.",
            )
        except Exception:
            log.exception("Could not send cancellation summary")
        raise
    finally:
        active_job = None


async def handle_count(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global active_job
    if not is_owner(update):
        return
    raw = (update.effective_message.text or "").strip()
    if not raw.isdigit():
        await update.effective_message.reply_text(
            "Отправь целое число от 1 до "
            f"{MAX_MESSAGES} или команду /stop."
        )
        return
    count = int(raw)
    if not 1 <= count <= MAX_MESSAGES:
        await update.effective_message.reply_text(
            f"Можно отправить от 1 до {MAX_MESSAGES} сообщений за запуск."
        )
        return
    if active_job and not active_job.done():
        await update.effective_message.reply_text(
            "Отправка уже идёт. Сначала отправь /stop."
        )
        return

    active_job = asyncio.create_task(run_test(OWNER_CHAT_ID, count, app_ref))
    await update.effective_message.reply_text(
        f"Запускаю {count} тестовых сообщений с интервалом {SEND_INTERVAL:g} секунда. "
        "Все сообщения будут отправлены только в твой личный чат. "
        "Для остановки отправь /stop."
    )


async def post_init(app: Application) -> None:
    global worker_bots, app_ref
    from telegram import Bot
    app_ref = app
    worker_bots = [Bot(token=token) for token in WORKER_TOKENS]
    for index, bot in enumerate(worker_bots, start=1):
        try:
            me = await bot.get_me()
            log.info("Worker %s ready: @%s", index, me.username)
        except Exception as exc:
            raise RuntimeError(
                f"Не удалось подключить вспомогательного бота №{index}. Проверь токен."
            ) from exc


async def post_shutdown(app: Application) -> None:
    global worker_bots
    for bot in worker_bots:
        await bot.shutdown()


def main() -> None:
    app = (
        Application.builder()
        .token(MAIN_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_count))
    log.info("Controller is starting")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
