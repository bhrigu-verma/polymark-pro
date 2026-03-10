"""Telegram command and callback handlers."""
from __future__ import annotations
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from telegram import Update
from telegram.ext import ContextTypes
from sqlalchemy import select, func

from backend.database import async_session
from backend.models import User, Alert, Market
from backend.services.polymarket import polymarket_client
from backend.config import get_settings
from bot.keyboards import (
    main_menu_keyboard, market_action_keyboard, outcome_keyboard, alert_delete_keyboard,
    search_filter_keyboard, trending_filter_keyboard, categories_keyboard, market_card_keyboard,
    edge_commands_keyboard,
)
from bot.trading_handlers import create_wallet_callback, wallet_menu

logger = logging.getLogger(__name__)
settings = get_settings()

# Pagination settings
MARKETS_PER_PAGE = 5


# ---- Helper Functions ----

def format_volume(volume) -> str:
    """Format volume with K/M/B suffixes."""
    try:
        v = float(volume or 0)
        if v >= 1_000_000_000:
            return f"${v / 1_000_000_000:.1f}B"
        elif v >= 1_000_000:
            return f"${v / 1_000_000:.1f}M"
        elif v >= 1_000:
            return f"${v / 1_000:.0f}K"
        return f"${v:.0f}"
    except (TypeError, ValueError):
        return "$0"


def format_date(end_date_str: str) -> str:
    """Format end date to readable format with days remaining."""
    if not end_date_str:
        return "Unknown"
    try:
        end_date = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
        now = datetime.now(end_date.tzinfo)
        days_left = (end_date - now).days
        if days_left < 0:
            return f"Ended {abs(days_left)} days ago"
        elif days_left == 0:
            return "Ends today"
        elif days_left == 1:
            return "Ends tomorrow"
        elif days_left < 30:
            return f"{end_date.strftime('%b %d')} ({days_left} days)"
        else:
            return end_date.strftime("%b %d, %Y")
    except (ValueError, AttributeError):
        return end_date_str[:10] if end_date_str else "Unknown"


def parse_price(prices_data) -> tuple[float, float]:
    """Parse outcome prices from various formats."""
    import json
    try:
        if isinstance(prices_data, str):
            prices = json.loads(prices_data)
        else:
            prices = prices_data
        if prices and len(prices) >= 2:
            return float(prices[0]), float(prices[1])
        elif prices:
            yes_price = float(prices[0])
            return yes_price, 1 - yes_price
    except (ValueError, TypeError, json.JSONDecodeError, IndexError):
        pass
    return 0.0, 0.0


def format_price_change(change: float) -> str:
    """Format price change with arrow."""
    if change is None or change == 0:
        return "—"
    arrow = "↑" if change > 0 else "↓"
    return f"{arrow}{abs(change):.1f}%"


def format_spread(spread: float) -> str:
    """Format bid-ask spread as percentage."""
    if spread is None or spread == 0:
        return "—"
    return f"{spread * 100:.1f}%"


def get_rich_market_card(m: dict, index: int = 1) -> str:
    """Build a rich market card with all available data."""
    question = m.get("question", "Unknown Market")
    volume = float(m.get("volume", 0) or 0)
    volume_24hr = float(m.get("volume24hr", 0) or 0)
    liquidity = float(m.get("liquidity", m.get("liquidityNum", 0) or 0))
    end_date = m.get("endDate", m.get("end_date", ""))
    price_change_1d = m.get("oneDayPriceChange", m.get("price_change_1d", 0))
    best_bid = m.get("bestBid")
    best_ask = m.get("bestAsk")
    spread = m.get("spread")
    slug = m.get("slug", "")

    # Parse prices
    yes_price, no_price = parse_price(m.get("outcomePrices"))
    if yes_price == 0 and no_price == 0:
        # Try alternative fields
        yes_price = float(m.get("yes_price", 0) or 0)
        no_price = float(m.get("no_price", 0) or 0)

    # Format the card
    lines = []

    # Header with question
    lines.append(f"📊 <b>{question[:80]}</b>")
    lines.append("")

    # Prices with spread
    if best_bid and best_ask:
        spread_val = float(best_ask) - float(best_bid)
        lines.append(f"💰 YES: {yes_price * 100:.1f}% | NO: {no_price * 100:.1f}%")
    else:
        lines.append(f"💰 YES: {yes_price * 100:.1f}% | NO: {no_price * 100:.1f}%")

    # Volume and 24h change
    vol_24h_str = format_volume(volume_24hr) if volume_24hr else format_volume(volume)
    lines.append(f"📊 Volume: {format_volume(volume)} (24h: {vol_24h_str})")

    # Liquidity
    if liquidity:
        lines.append(f"💧 Liquidity: {format_volume(liquidity)}")

    # End date
    if end_date:
        lines.append(f"📅 Ends: {format_date(end_date)}")

    # Price change
    if price_change_1d:
        lines.append(f"📈 24h Change: {format_price_change(float(price_change_1d) * 100)}")

    # Spread
    if spread:
        lines.append(f"🔄 Spread: {format_spread(float(spread))}")
    elif best_bid and best_ask:
        spread_val = (float(best_ask) - float(best_bid)) / ((float(best_ask) + float(best_bid)) / 2) if (float(best_ask) + float(best_bid)) > 0 else 0
        lines.append(f"🔄 Spread: {format_spread(spread_val)}")
    
    # Add Polymarket link if slug is available
    if slug:
        lines.append("")
        lines.append(f"🔗 <a href='https://polymarket.com/event/{slug}'>View on Polymarket</a>")

    return "\n".join(lines)


# ---- Command Handlers ----

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command - register user and show menu."""
    tg_user = update.effective_user
    async with async_session() as db:
        result = await db.execute(select(User).where(User.telegram_id == tg_user.id))
        user = result.scalar_one_or_none()
        if not user:
            user = User(telegram_id=tg_user.id, username=tg_user.username)
            db.add(user)
            await db.commit()

    await update.message.reply_text(
        f"👋 Welcome to <b>Polymark Pro</b>, {tg_user.first_name}!\n\n"
        f"Your prediction market intelligence platform.\n\n"
        f"<b>Commands:</b>\n"
        f"🔍 /search &lt;query&gt; - Search markets\n"
        f"📊 /trending [N] - Top markets (default 10)\n"
        f"🔥 /hot - High volume + price movement\n"
        f"📈 /movers - Biggest price movers\n"
        f"🆕 /new - Recently created\n"
        f"⏰ /closing - Ending soon\n"
        f"🐋 /whale - High liquidity\n"
        f"💎 /cheap - Under 10¢ plays\n"
        f"💰 /bigmoney - Where smart money is\n"
        f"🏷 /categories - Browse by category\n"
        f"🔔 /alerts - Your alerts\n\n"
        f"🆓 Free tier: {settings.free_alert_limit} alerts\n"
        f"⭐ Pro ($9.99/mo): Unlimited everything",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    await update.message.reply_text(
        "<b>Polymark Pro Commands</b>\n\n"
        "/start - Main menu\n"
        "/search &lt;query&gt; - Search markets\n"
        "/trending [N] - Trending markets\n"
        "/hot - High activity markets\n"
        "/movers - Biggest price movers\n"
        "/new - Recently created\n"
        "/closing - Ending soon\n"
        "/whale - High liquidity\n"
        "/cheap - Under 10¢ plays\n"
        "/bigmoney - Highest volume\n"
        "/categories - Browse categories\n"
        "/alerts - Your alerts\n"
        "/help - This message\n",
        parse_mode="HTML",
    )


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /search <query> command."""
    if not context.args:
        context.user_data["awaiting_search"] = True
        await update.message.reply_text("🔍 Enter your search query:")
        return

    query = " ".join(context.args)
    await _do_search(update, context, query)


async def alerts_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /alerts command - list active alerts."""
    tg_id = update.effective_user.id
    async with async_session() as db:
        result = await db.execute(
            select(Alert, Market.question)
            .join(Market, Alert.market_id == Market.id)
            .join(User, Alert.user_id == User.id)
            .where(User.telegram_id == tg_id, Alert.triggered == False)
            .order_by(Alert.created_at.desc())
        )
        rows = result.all()

    if not rows:
        await update.message.reply_text("No active alerts. Use /search to find markets and create alerts.")
        return

    text = "🔔 <b>Your Active Alerts</b>\n\n"
    for alert, question in rows:
        target = f"{float(alert.target_value) * 100:.0f}%" if alert.target_value else "N/A"
        text += (
            f"• <b>{question[:60]}</b>\n"
            f"  Type: {alert.alert_type} | {alert.outcome.upper()} @ {target}\n\n"
        )
    await update.message.reply_text(text, parse_mode="HTML")

    for alert, question in rows:
        await update.message.reply_text(
            f"Alert #{alert.id}: {question[:50]}",
            reply_markup=alert_delete_keyboard(alert.id),
        )


async def trending_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /trending [N] command."""
    limit = 10
    if context.args:
        try:
            limit = min(int(context.args[0]), 25)
        except ValueError:
            pass

    await _show_trending(update, context, limit=limit)


async def hot_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /hot - high volume + price movement."""
    await _show_edge_markets(update, context, "hot", "🔥 Hot Markets (High Volume + Movement)")


async def movers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /movers - biggest price movers."""
    await _show_edge_markets(update, context, "movers", "📈 Biggest Price Movers (24h)")


async def new_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /new - recently created markets."""
    await _show_edge_markets(update, context, "new", "🆕 New Markets")


async def closing_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /closing - markets ending soon."""
    await _show_edge_markets(update, context, "closing", "⏰ Markets Closing Soon")


async def whale_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /whale - high liquidity markets."""
    await _show_edge_markets(update, context, "whale", "🐋 High Liquidity Markets")


async def cheap_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cheap - YES or NO under 10 cents."""
    await _show_cheap_markets(update, context)


async def bigmoney_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /bigmoney - highest 24h volume."""
    await _show_edge_markets(update, context, "bigmoney", "💰 Big Money (Highest Volume)")


async def categories_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /categories - browse by category."""
    try:
        tags = await polymarket_client.get_tags()
    except Exception as e:
        logger.error(f"Failed to fetch tags: {e}")
        await update.message.reply_text("❌ Could not load categories. Please try again.")
        return

    if not tags:
        await update.message.reply_text("No categories available.")
        return

    await update.message.reply_text(
        "🏷 <b>Categories</b>\n\nSelect a category to browse markets:",
        parse_mode="HTML",
        reply_markup=categories_keyboard(tags),
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command."""
    tg_id = update.effective_user.id
    async with async_session() as db:
        result = await db.execute(select(User).where(User.telegram_id == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await update.message.reply_text("Not registered. Use /start first.")
            return

        count_result = await db.execute(
            select(func.count(Alert.id)).where(Alert.user_id == user.id, Alert.triggered == False)
        )
        active_alerts = count_result.scalar()

    tier_emoji = "⭐" if user.tier == "pro" else "🆓"
    await update.message.reply_text(
        f"<b>Account Status</b>\n\n"
        f"Tier: {tier_emoji} {user.tier.upper()}\n"
        f"Active alerts: {active_alerts}\n"
        f"Wallet: {'Connected' if user.wallet_address else 'Not connected'}\n",
        parse_mode="HTML",
    )





# ---- Callback Handlers ----

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard callbacks."""
    query = update.callback_query
    await query.answer()
    data = query.data

    # Main menu
    if data == "main_menu":
        await query.edit_message_text(
            "Choose an option:", reply_markup=main_menu_keyboard(), parse_mode="HTML",
        )

    # Navigation callbacks
    elif data == "search_markets":
        context.user_data["awaiting_search"] = True
        await query.edit_message_text("🔍 Enter your search query:")

    elif data == "my_alerts":
        await alerts_command(update, context)

    elif data == "trending":
        await _show_trending(update, context, edit_message=query)

    elif data == "hot":
        await _show_edge_markets(update, context, "hot", "🔥 Hot Markets", edit_message=query)

    elif data == "movers":
        await _show_edge_markets(update, context, "movers", "📈 Biggest Price Movers", edit_message=query)

    elif data == "new_markets":
        await _show_edge_markets(update, context, "new", "🆕 New Markets", edit_message=query)

    elif data == "categories":
        await _show_categories(update, context, edit_message=query)

    elif data == "upgrade":
        await query.edit_message_text(
            "⭐ <b>Upgrade to Pro - $9.99/mo</b>\n\n"
            "• Unlimited alerts\n"
            "• Unlimited market tracking\n"
            "• Priority notifications\n"
            "• Volume spike alerts\n\n"
            "Payment integration coming soon! Stay tuned.",
            parse_mode="HTML",
        )

    # Search filter callbacks
    elif data.startswith("search_sort:"):
        parts = data.split(":")
        query_text = parts[1]
        sort = parts[2]
        filter_val = parts[3] if len(parts) > 3 else "none"
        page = int(parts[4]) if len(parts) > 4 else 1
        await _do_search(update, context, query_text, sort=sort, filter_val=filter_val if filter_val != "none" else None, page=page, edit_message=query)

    elif data.startswith("search_filter:"):
        parts = data.split(":")
        query_text = parts[1]
        sort = parts[2]
        filter_val = parts[3]
        page = int(parts[4]) if len(parts) > 4 else 1
        await _do_search(update, context, query_text, sort=sort, filter_val=filter_val, page=page, edit_message=query)

    elif data.startswith("search_page:"):
        parts = data.split(":")
        query_text = parts[1]
        sort = parts[2]
        filter_val = parts[3] if len(parts) > 3 else "none"
        page = int(parts[-1])
        await _do_search(update, context, query_text, sort=sort, filter_val=filter_val if filter_val != "none" else None, page=page, edit_message=query)

    # Trending filter callbacks
    elif data.startswith("trending_sort:"):
        parts = data.split(":")
        sort_by = parts[1]
        limit = int(parts[2])
        page = int(parts[3])
        await _show_trending(update, context, limit=limit, sort_by=sort_by, page=page, edit_message=query)

    elif data.startswith("trending_limit:"):
        parts = data.split(":")
        limit = int(parts[1])
        sort_by = parts[2]
        page = int(parts[3])
        await _show_trending(update, context, limit=limit, sort_by=sort_by, page=page, edit_message=query)

    elif data.startswith("trending_page:"):
        parts = data.split(":")
        sort_by = parts[1]
        limit = int(parts[2])
        page = int(parts[3])
        await _show_trending(update, context, limit=limit, sort_by=sort_by, page=page, edit_message=query)

    # Category callbacks
    elif data.startswith("category:"):
        tag_id = data.split(":")[1]
        await _show_category_markets(update, context, tag_id, edit_message=query)

    elif data.startswith("categories_page:"):
        page = int(data.split(":")[1])
        await _show_categories(update, context, page=page, edit_message=query)

    # Edge command callbacks
    elif data.startswith("edge:"):
        edge_type = data.split(":")[1]
        edge_titles = {
            "hot": "🔥 Hot Markets",
            "movers": "📈 Price Movers",
            "new": "🆕 New Markets",
            "closing": "⏰ Closing Soon",
            "whale": "🐋 High Liquidity",
            "cheap": "💎 Cheap Plays",
            "bigmoney": "💰 Big Money",
        }
        await _show_edge_markets(update, context, edge_type, edge_titles.get(edge_type, "Markets"), edit_message=query)

    # Alert callbacks
    elif data.startswith("alert_"):
        parts = data.split(":")
        alert_type_map = {
            "alert_above": "price_above",
            "alert_below": "price_below",
            "alert_volume": "volume_spike",
            "alert_resolve": "resolution",
            "alert_menu": "menu",
        }
        action = parts[0]
        market_id = parts[1]
        alert_type = alert_type_map.get(action)

        if alert_type == "resolution":
            await _create_alert(update, context, market_id, "resolution", "yes", None)
            return

        if alert_type == "volume_spike":
            context.user_data["awaiting_price"] = True
            context.user_data["pending_alert"] = {
                "market_id": market_id, "alert_type": alert_type, "outcome": "yes",
            }
            await query.edit_message_text("Enter volume threshold in dollars (e.g. 100000):")
            return

        if alert_type == "menu":
            # Fetch market to get slug for clickable link
            market = await _get_cached_market(market_id, context)
            slug = market.get("slug") if market else None
            await query.edit_message_text(
                "Choose alert type:",
                reply_markup=market_action_keyboard(market_id, slug),
            )
            return

        await query.edit_message_text(
            "Which outcome?", reply_markup=outcome_keyboard(market_id, alert_type),
        )

    elif data.startswith("outcome_"):
        parts = data.split(":")
        outcome = "yes" if "yes" in parts[0] else "no"
        alert_type = parts[1]
        market_id = parts[2]

        context.user_data["awaiting_price"] = True
        context.user_data["pending_alert"] = {
            "market_id": market_id, "alert_type": alert_type, "outcome": outcome,
        }
        await query.edit_message_text(
            f"Enter target price as a percentage (1-99).\n"
            f"Example: 75 means alert when {outcome.upper()} hits 75%"
        )

    elif data.startswith("delete_alert:"):
        alert_id = int(data.split(":")[1])
        tg_id = update.effective_user.id
        async with async_session() as db:
            result = await db.execute(
                select(Alert).join(User).where(
                    Alert.id == alert_id, User.telegram_id == tg_id,
                )
            )
            alert = result.scalar_one_or_none()
            if alert:
                await db.delete(alert)
                await db.commit()
                await query.edit_message_text(f"🗑 Alert #{alert_id} deleted.")
            else:
                await query.edit_message_text("Alert not found.")

    elif data.startswith("view_market:"):
        market_id = data.split(":")[1]
        await _show_market_detail(update, context, market_id, edit_message=query)

    elif data.startswith("wallet_"):
        await create_wallet_callback(update, context)

    elif data.startswith("trade_buy:"):
        await trade_buy_callback(update, context)

    elif data == "back_to_results":

        # Re-show last search/trending results
        last_results = context.user_data.get("last_results")
        if last_results:
            title = last_results.get("title", "Results")
            markets = last_results.get("markets", [])
            await _display_markets(update, context, markets, title, edit_message=query)


# ---- Internal Functions ----

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle plain text messages (for conversation flows)."""
    if context.user_data.get("awaiting_trade_amount"):
        await trade_amount_handler(update, context)
        return

    if context.user_data.get("awaiting_search"):
        query = update.message.text
        context.user_data["awaiting_search"] = False
        await _do_search(update, context, query)
        return

    if context.user_data.get("awaiting_price"):
        pending = context.user_data.pop("pending_alert")
        context.user_data["awaiting_price"] = False
        try:
            value = float(update.message.text)
            if pending["alert_type"] == "volume_spike":
                if value <= 0:
                    await update.message.reply_text("Volume threshold must be positive.")
                    return
            else:
                if not (1 <= value <= 99):
                    await update.message.reply_text("Price must be between 1 and 99.")
                    return
            await _create_alert(
                update, context, pending["market_id"], pending["alert_type"],
                outcome=pending["outcome"],
                target_value=value,
            )
            return
        except ValueError:
            await update.message.reply_text("Invalid input. Please enter a number.")
            return

    await update.message.reply_text("Use /help to see available commands.")


async def _do_search(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    query: str,
    sort: str = "volume",
    filter_val: str = None,
    page: int = 1,
    edit_message=None,
):
    """Execute market search and show results."""
    # Convert sort/filter to API params
    sort_field = "volume"
    if sort == "liquidity":
        sort_field = "liquidity"
    elif sort == "recent":
        sort_field = "createdAt"

    markets = await polymarket_client.search_markets(
        query, sort_by=sort_field,
    )
    
    # Client-side filtering if API doesn't support it fully
    if filter_val:
        limit_val = 0
        if filter_val == "100k":
            limit_val = 100_000
        elif filter_val == "1m":
            limit_val = 1_000_000
        elif filter_val == "10m":
            limit_val = 10_000_000
        
        markets = [m for m in markets if float(m.get("volume", 0) or 0) >= limit_val]

    # Clean up results (filter out closed if needed, etc.)
    active_markets = [m for m in markets if not m.get("closed")]

    if not active_markets:
        msg = f"No markets found for '{query}'."
        if edit_message:
            await edit_message.edit_message_text(msg)
        else:
            await update.message.reply_text(msg)
        return

    # Pagination
    total_markets = len(active_markets)
    start_idx = (page - 1) * MARKETS_PER_PAGE
    end_idx = start_idx + MARKETS_PER_PAGE
    page_markets = active_markets[start_idx:end_idx]

    # Store for "Back to Results"
    context.user_data["last_results"] = {"title": f"🔍 '{query}'", "markets": active_markets}

    # Build response
    text = f"🔍 <b>Results for '{query}' ({total_markets})</b>\n\n"
    keyboard = []
    
    for m in page_markets:
        yes_price = 0.0
        prices = m.get("outcomePrices")
        if prices:
            import json
            try:
                p = json.loads(prices)
                yes_price = float(p[0])
            except:
                pass
        
        text += (
            f"• <b>{m['question']}</b>\n"
            f"  Vol: {format_volume(m.get('volume'))} | YES: {yes_price:.2f}\n"
            f"  /view_{m['id']}\n\n" # Command to view detail
        )
        # Add button for each market? No, too many buttons.
        # Just list them.

    # Filter/Sort Keyboard
    keyboard = search_filter_keyboard(query, sort, filter_val, page)
    
    # Add pagination buttons manually if needed, but search_filter_keyboard handles it?
    # No, search_filter_keyboard is complex. Let's make sure it handles pagination.
    # It does in keyboards.py, but we need next/prev logic there.
    # For now, let's trust the keyboard builder.
    
    # Create navigation row if needed
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"search_page:{query}:{sort}:{filter_val or 'none'}:{page - 1}"))
    if end_idx < total_markets:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"search_page:{query}:{sort}:{filter_val or 'none'}:{page + 1}"))
    if nav_row:
        # Append to existing keyboard
        keyboard.inline_keyboard.append(nav_row)

    if edit_message:
        await edit_message.edit_message_text(text, parse_mode="HTML", reply_markup=keyboard)
    else:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)


async def _show_trending(update: Update, context: ContextTypes.DEFAULT_TYPE, limit: int = 10, sort_by: str = "volume", page: int = 1, edit_message=None):
    """Show trending markets."""
    markets = await polymarket_client.get_top_markets(limit=50) # Fetch more for local paging
    
    # Sort
    if sort_by == "liquidity":
        markets.sort(key=lambda x: float(x.get("liquidity", 0) or 0), reverse=True)
    elif sort_by == "newest":
        markets.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    else:
        # Default volume (already sorted by API usually)
        markets.sort(key=lambda x: float(x.get("volume", 0) or 0), reverse=True)

    total_markets = len(markets)
    start_idx = (page - 1) * MARKETS_PER_PAGE
    end_idx = start_idx + MARKETS_PER_PAGE
    page_markets = markets[start_idx:end_idx]
    
    context.user_data["last_results"] = {"title": "📊 Trending", "markets": markets}

    text = f"📊 <b>Trending Markets</b>\n\n"
    for i, m in enumerate(page_markets, start=start_idx + 1):
        yes_price = 0.0
        prices = m.get("outcomePrices")
        if prices:
             import json
             try:
                 p = json.loads(prices)
                 yes_price = float(p[0])
             except:
                 pass
        text += (
            f"{i}. <b>{m['question']}</b>\n"
            f"   Vol: {format_volume(m.get('volume'))} | YES: {yes_price:.2f}\n"
             f"  /view_{m['id']}\n\n"
        )

    # Keyboard
    keyboard = trending_filter_keyboard(sort_by, limit, page)
    
     # Add pagination buttons manually
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"trending_page:{sort_by}:{limit}:{page - 1}"))
    if end_idx < total_markets:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"trending_page:{sort_by}:{limit}:{page + 1}"))
    if nav_row:
        keyboard.inline_keyboard.append(nav_row)

    if edit_message:
        await edit_message.edit_message_text(text, parse_mode="HTML", reply_markup=keyboard)
    else:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)


async def _show_edge_markets(update: Update, context: ContextTypes.DEFAULT_TYPE, edge_type: str, title: str, edit_message=None):
    """Show specialized market lists."""
    markets = []
    if edge_type == "hot":
        markets = await polymarket_client.search_markets("", sort_by="volume") # Proxy for now
        # Ideally check price change
    elif edge_type == "new":
        markets = await polymarket_client.search_markets("", sort_by="createdAt")
    elif edge_type == "liquidity" or edge_type == "whale":
        markets = await polymarket_client.search_markets("", sort_by="liquidity")
    else:
        markets = await polymarket_client.get_top_markets()

    # Apply edge filters (mock logic for prototype)
    if edge_type == "cheap":
        markets = [m for m in markets if float(parse_price(m.get("outcomePrices"))[0]) < 0.10]
    
    markets = markets[:10]
    context.user_data["last_results"] = {"title": title, "markets": markets}

    await _display_markets(update, context, markets, title, edit_message)


async def _show_cheap_markets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show cheap markets."""
    markets = await polymarket_client.get_top_markets(limit=100)
    cheap_markets = []
    for m in markets:
        yes, no = parse_price(m.get("outcomePrices"))
        if (yes > 0 and yes < 0.10) or (no > 0 and no < 0.10):
            cheap_markets.append(m)
            if len(cheap_markets) >= 10:
                break
    
    context.user_data["last_results"] = {"title": "💎 Cheap Plays (<10¢)", "markets": cheap_markets}
    await _display_markets(update, context, cheap_markets, "💎 Cheap Plays (<10¢)")


async def _show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 1, edit_message=None):
    """Show category browser."""
    tags = await polymarket_client.get_tags()
    
    # Pagination
    TAGS_PER_PAGE = 10
    total_tags = len(tags)
    start_idx = (page - 1) * TAGS_PER_PAGE
    end_idx = start_idx + TAGS_PER_PAGE
    page_tags = tags[start_idx:end_idx]

    keyboard = categories_keyboard(page_tags)
    
    # Pagination row
    nav_row = []
    if page > 1:
         nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"categories_page:{page - 1}"))
    if end_idx < total_tags:
         nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"categories_page:{page + 1}"))
    if nav_row:
        keyboard.inline_keyboard.append(nav_row)

    msg = "🏷 <b>Categories</b>\n\nSelect a category:"
    if edit_message:
        await edit_message.edit_message_text(msg, parse_mode="HTML", reply_markup=keyboard)
    else:
        await update.message.reply_text(msg, parse_mode="HTML", reply_markup=keyboard)


async def _show_category_markets(update: Update, context: ContextTypes.DEFAULT_TYPE, tag_id: str, edit_message=None):
    """Show markets in a category."""
    # Need to implement category search in client. Assuming search_markets handles tag or keyword.
    # Polymarket API usually filters by tag_id.
    # For now, let's just search by tag label if we can find it, or just show placeholders.
    markets = await polymarket_client.search_markets(tag_id) # Using tag_id as query for now
    
    context.user_data["last_results"] = {"title": f"🏷 Category: {tag_id}", "markets": markets}
    await _display_markets(update, context, markets, f"🏷 Markets in {tag_id}", edit_message)


async def _display_markets(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    markets: list[dict],
    title: str,
    edit_message=None,
):
    """Generic market list display helper."""
    if not markets:
        msg = f"No markets found for {title}."
        if edit_message:
            await edit_message.edit_message_text(msg)
        else:
            await update.message.reply_text(msg)
        return

    text = f"<b>{title}</b>\n\n"
    for m in markets[:MARKETS_PER_PAGE]: # Show first page
         yes_price = 0.0
         prices = m.get("outcomePrices")
         if prices:
             import json
             try:
                 p = json.loads(prices)
                 yes_price = float(p[0])
             except:
                 pass
         text += (
             f"• <b>{m['question']}</b>\n"
             f"  Vol: {format_volume(m.get('volume'))} | YES: {yes_price:.2f}\n"
             f"  /view_{m['id']}\n\n"
         )
    
    # Simple back button?
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Refresh", callback_data=f"edge:hot")], # Placeholder
        [InlineKeyboardButton("« Main Menu", callback_data="main_menu")]
    ])
    
    if edit_message:
        await edit_message.edit_message_text(text, parse_mode="HTML", reply_markup=keyboard)
    else:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)


async def _show_market_detail(update: Update, context: ContextTypes.DEFAULT_TYPE, market_id: str, edit_message=None):
    """Show full market detail card."""
    market = await _get_cached_market(market_id, context) # Helper to get from cache or API
    
    if not market:
        # Fetch fresh
        market = await polymarket_client.get_market(market_id)
        if not market:
             msg = "Market not found."
             if edit_message:
                 await edit_message.edit_message_text(msg)
             else:
                 await update.message.reply_text(msg)
             return

    card = get_rich_market_card(market)
    slug = market.get("slug")
    keyboard = market_action_keyboard(market_id, slug)

    if edit_message:
        await edit_message.edit_message_text(card, parse_mode="HTML", reply_markup=keyboard)
    else:
        await update.message.reply_text(card, parse_mode="HTML", reply_markup=keyboard)


async def _get_cached_market(market_id: str, context: ContextTypes.DEFAULT_TYPE) -> dict:
    """Helper to retrieve market data from context cache or API."""
    # Check last results
    last_results = context.user_data.get("last_results", {})
    markets = last_results.get("markets", [])
    for m in markets:
        if m["id"] == market_id:
            return m
    
    # Check pending alert cache?
    return await polymarket_client.get_market(market_id)


async def _create_alert(update: Update, context: ContextTypes.DEFAULT_TYPE, market_id: str, alert_type: str, outcome: str, target_value: float):
    """Create the alert in DB."""
    tg_id = update.effective_user.id
    async with async_session() as db:
        # Get user
        result = await db.execute(select(User).where(User.telegram_id == tg_id))
        user = result.scalar_one_or_none()
        if not user:
             # Should create user locally if not exists
             user = User(telegram_id=tg_id, username=update.effective_user.username)
             db.add(user)
             await db.commit()

        # Check limits
        if user.tier == "free":
             count_res = await db.execute(select(func.count(Alert.id)).where(Alert.user_id == user.id, Alert.triggered == False))
             count = count_res.scalar()
             if count >= settings.free_alert_limit:
                 msg = (
                     f"❌ <b>Alert Limit Reached ({settings.free_alert_limit}/{settings.free_alert_limit})</b>\n\n"
                     f"Upgrade to Pro for unlimited alerts!"
                 )
                 # Show upgrade keyboard
                 keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("⭐ Upgrade to Pro", callback_data="upgrade")]])
                 if update.callback_query:
                     await update.callback_query.edit_message_text(msg, parse_mode="HTML", reply_markup=keyboard)
                 else:
                     await update.message.reply_text(msg, parse_mode="HTML", reply_markup=keyboard)
                 return

        alert = Alert(
            user_id=user.id,
            market_id=market_id,
            alert_type=alert_type,
            outcome=outcome,
            target_value=target_value if target_value is not None else 0, # Resolution alert target is irrelevant
        )
        db.add(alert)
        await db.commit()

    msg = f"✅ Alert Set!\n\nType: {alert_type}"
    if target_value:
        msg += f"\nTarget: {target_value * 100:.0f}%"
    
    if update.callback_query:
        await update.callback_query.edit_message_text(msg)
    else:
        await update.message.reply_text(msg)
