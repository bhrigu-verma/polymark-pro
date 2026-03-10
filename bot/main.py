"""Telegram bot entry point - runs both bot and FastAPI together."""
import asyncio
import logging
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler,
    filters,
)
import uvicorn

from backend.config import get_settings
from bot.handlers import (
    start_handler, help_handler, search_command, alerts_command,
    trending_command, status_command, text_handler, callback_handler,
    hot_command, movers_command, new_command, closing_command,
    whale_command, cheap_command, bigmoney_command, categories_command,
)
from bot.trading_handlers import wallet_menu, buy_handler


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()


def create_bot_app():
    """Build the Telegram bot application."""
    app = ApplicationBuilder().token(settings.telegram_bot_token).build()

    # Command handlers
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("help", help_handler))
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(CommandHandler("alerts", alerts_command))
    app.add_handler(CommandHandler("trending", trending_command))
    app.add_handler(CommandHandler("status", status_command))

    # New command handlers
    app.add_handler(CommandHandler("hot", hot_command))
    app.add_handler(CommandHandler("movers", movers_command))
    app.add_handler(CommandHandler("new", new_command))
    app.add_handler(CommandHandler("closing", closing_command))
    app.add_handler(CommandHandler("whale", whale_command))
    app.add_handler(CommandHandler("cheap", cheap_command))
    app.add_handler(CommandHandler("bigmoney", bigmoney_command))
    app.add_handler(CommandHandler("categories", categories_command))
    app.add_handler(CommandHandler("wallet", wallet_menu))
    app.add_handler(CommandHandler("buy", buy_handler))

    # Callback query handler (inline keyboards)
    app.add_handler(CallbackQueryHandler(callback_handler))

    # Plain text handler (conversation flows)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    return app


async def run_fastapi():
    """Run FastAPI server."""
    from backend.main import app as fastapi_app
    config = uvicorn.Config(fastapi_app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()


async def main():
    """Run bot and API concurrently."""
    # Initialize database tables
    from backend.database import init_db
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database ready")

    bot_app = create_bot_app()

    # Start bot polling and FastAPI server concurrently
    async with bot_app:
        await bot_app.start()
        logger.info("Telegram bot started")

        # Run FastAPI in background
        api_task = asyncio.create_task(run_fastapi())

        # Run bot polling
        await bot_app.updater.start_polling()
        logger.info("Bot is polling for updates...")

        try:
            # Keep running until interrupted
            await asyncio.Event().wait()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Shutting down...")
        finally:
            await bot_app.updater.stop()
            await bot_app.stop()
            api_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
