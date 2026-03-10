"""Telegram notification service."""
import logging
from telegram import Bot
from backend.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class NotificationService:
    def __init__(self):
        self.bot = Bot(token=settings.telegram_bot_token)

    async def send_alert(self, telegram_id: int, message: str) -> bool:
        """Send an alert message to a user."""
        try:
            await self.bot.send_message(
                chat_id=telegram_id,
                text=message,
                parse_mode="HTML",
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send notification to {telegram_id}: {e}")
            return False

    async def send_price_alert(
        self, telegram_id: int, market_question: str, outcome: str,
        current_price: float, target_price: float, alert_type: str,
    ) -> bool:
        direction = "above" if alert_type == "price_above" else "below"
        price_pct = f"{current_price * 100:.1f}%"
        target_pct = f"{target_price * 100:.1f}%"
        message = (
            f"🔔 <b>Price Alert Triggered!</b>\n\n"
            f"📊 <b>{market_question}</b>\n\n"
            f"Outcome: <b>{outcome.upper()}</b>\n"
            f"Current price: <b>{price_pct}</b>\n"
            f"Target ({direction}): {target_pct}\n\n"
            f"<i>Polymark Pro</i>"
        )
        return await self.send_alert(telegram_id, message)

    async def send_volume_alert(
        self, telegram_id: int, market_question: str, volume: float,
    ) -> bool:
        message = (
            f"📈 <b>Volume Spike Detected!</b>\n\n"
            f"📊 <b>{market_question}</b>\n\n"
            f"Volume: <b>${volume:,.0f}</b>\n\n"
            f"<i>Polymark Pro</i>"
        )
        return await self.send_alert(telegram_id, message)

    async def send_resolution_alert(
        self, telegram_id: int, market_question: str,
    ) -> bool:
        message = (
            f"✅ <b>Market Resolved!</b>\n\n"
            f"📊 <b>{market_question}</b>\n\n"
            f"This market has been resolved.\n\n"
            f"<i>Polymark Pro</i>"
        )
        return await self.send_alert(telegram_id, message)


notification_service = NotificationService()
