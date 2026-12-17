"""MyPadi Telegram bot entry point."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

from telegram import BotCommand
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from bot.handlers import (
    error_handler,
    consultation_command,
    detect_command,
    history_command,
    photo_handler,
    start_command,
    text_handler,
    unsupported_file_handler,
)
from config import TELEGRAM_BOT_TOKEN
from config import OLLAMA_MODEL
from services.ollama_service import check_ollama_model


logger = logging.getLogger(__name__)


async def _post_init(application: Application) -> None:
    await application.bot.set_my_commands([
        BotCommand("start", "Mulai atau reset sesi"),
        BotCommand("deteksi", "Analisis foto daun padi"),
        BotCommand("konsultasi", "Konsultasi dengan AI lokal"),
        BotCommand("riwayat", "Lihat riwayat analisis"),
    ])
    try:
        await check_ollama_model()
        logger.info("Ollama model available: %s", OLLAMA_MODEL)
    except Exception as exc:
        logger.warning("Ollama consultation is unavailable at startup: %s", exc)


async def _shutdown(application: Application) -> None:
    executor = application.bot_data.get("prediction_executor")
    if executor:
        await asyncio.to_thread(executor.shutdown, wait=True, cancel_futures=True)


def create_application(token: str | None = None) -> Application:
    bot_token = token or TELEGRAM_BOT_TOKEN
    if not bot_token:
        raise RuntimeError(
            "Token bot Telegram belum diatur. Tambahkan BOT_TOKEN ke file .env."
        )

    executor = ThreadPoolExecutor(
        max_workers=2,
        thread_name_prefix="mypadi-inference",
    )
    application = (
        Application.builder()
        .token(bot_token)
        .concurrent_updates(4)
        .connection_pool_size(16)
        .pool_timeout(10)
        .post_shutdown(_shutdown)
        .post_init(_post_init)
        .build()
    )
    application.bot_data["prediction_executor"] = executor

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("deteksi", detect_command))
    application.add_handler(CommandHandler("konsultasi", consultation_command))
    application.add_handler(CommandHandler("riwayat", history_command))
    application.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    application.add_handler(
        MessageHandler(filters.Document.ALL, unsupported_file_handler)
    )
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler)
    )
    application.add_error_handler(error_handler)
    return application


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError(
            "Token bot Telegram belum diatur. Tambahkan BOT_TOKEN ke file .env."
        )
    logger.info("Starting MyPadi Telegram bot")
    create_application().run_polling()


if __name__ == "__main__":
    main()
