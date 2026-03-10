"""Price polling and alert checking service."""
import logging
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import select, update
from backend.database import async_session
from backend.models import Alert, Market, User
from backend.services.polymarket import polymarket_client
from backend.services.notifications import notification_service

logger = logging.getLogger(__name__)


async def poll_and_check_alerts():
    """Main polling loop: fetch prices, check alerts, send notifications."""
    async with async_session() as db:
        # Get all markets that have active alerts
        result = await db.execute(
            select(Market.id).join(Alert, Alert.market_id == Market.id).where(
                Alert.triggered == False
            ).distinct()
        )
        market_ids = [row[0] for row in result.all()]

        if not market_ids:
            return

        logger.info(f"Polling {len(market_ids)} markets with active alerts")

        for market_id in market_ids:
            try:
                data = await polymarket_client.get_market(market_id)
                if not data:
                    continue

                # Update market cache
                yes_price = _extract_price(data, "yes")
                no_price = _extract_price(data, "no")
                volume = Decimal(str(data.get("volume", 0) or 0))
                resolved = data.get("closed", False) or data.get("resolved", False)

                await db.execute(
                    update(Market).where(Market.id == market_id).values(
                        outcome_yes_price=yes_price,
                        outcome_no_price=no_price,
                        volume=volume,
                        resolved=resolved,
                        last_fetched_at=datetime.now(timezone.utc),
                    )
                )

                # Check alerts for this market
                alert_result = await db.execute(
                    select(Alert, User).join(User, Alert.user_id == User.id).where(
                        Alert.market_id == market_id, Alert.triggered == False
                    )
                )

                for alert, user in alert_result.all():
                    triggered = _check_alert(alert, yes_price, no_price, volume, resolved)
                    if triggered:
                        await _fire_alert(alert, user, data, yes_price, no_price, volume)
                        alert.triggered = True
                        alert.triggered_at = datetime.now(timezone.utc)

                await db.commit()
            except Exception as e:
                logger.error(f"Error polling market {market_id}: {e}")
                continue


def _extract_price(data: dict, outcome: str) -> Decimal:
    """Extract price from Polymarket API response."""
    # Gamma API returns outcomePrices as a stringified JSON array
    try:
        prices_str = data.get("outcomePrices", "")
        if isinstance(prices_str, str) and prices_str:
            import json
            prices = json.loads(prices_str)
            idx = 0 if outcome == "yes" else 1
            return Decimal(str(prices[idx]))
    except (json.JSONDecodeError, IndexError, KeyError):
        pass
    return Decimal("0")


def _check_alert(
    alert: Alert, yes_price: Decimal, no_price: Decimal,
    volume: Decimal, resolved: bool,
) -> bool:
    """Check if an alert condition is met."""
    if alert.alert_type == "resolution":
        return resolved

    price = yes_price if alert.outcome == "yes" else no_price
    target = Decimal(str(alert.target_value))

    if alert.alert_type == "price_above":
        return price >= target
    elif alert.alert_type == "price_below":
        return price <= target
    elif alert.alert_type == "volume_spike":
        return volume >= target

    return False


async def _fire_alert(
    alert: Alert, user: User, data: dict,
    yes_price: Decimal, no_price: Decimal, volume: Decimal,
):
    """Send notification for a triggered alert."""
    question = data.get("question", "Unknown market")

    if alert.alert_type in ("price_above", "price_below"):
        price = float(yes_price if alert.outcome == "yes" else no_price)
        await notification_service.send_price_alert(
            telegram_id=user.telegram_id,
            market_question=question,
            outcome=alert.outcome,
            current_price=price,
            target_price=float(alert.target_value),
            alert_type=alert.alert_type,
        )
    elif alert.alert_type == "volume_spike":
        await notification_service.send_volume_alert(
            telegram_id=user.telegram_id,
            market_question=question,
            volume=float(volume),
        )
    elif alert.alert_type == "resolution":
        await notification_service.send_resolution_alert(
            telegram_id=user.telegram_id,
            market_question=question,
        )

    logger.info(f"Alert {alert.id} triggered for user {user.telegram_id}")
