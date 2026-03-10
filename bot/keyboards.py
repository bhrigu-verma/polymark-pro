"""Inline keyboard builders for the Telegram bot."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import Optional


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 Search Markets", callback_data="search_markets")],
        [InlineKeyboardButton("📊 Trending", callback_data="trending")],
        [InlineKeyboardButton("🔥 Hot", callback_data="hot")],
        [InlineKeyboardButton("📈 Movers", callback_data="movers")],
        [InlineKeyboardButton("🆕 New Markets", callback_data="new_markets")],
        [InlineKeyboardButton("🏷 Categories", callback_data="categories")],
        [InlineKeyboardButton("🔔 My Alerts", callback_data="my_alerts")],
        [InlineKeyboardButton("⭐ Upgrade to Pro", callback_data="upgrade")],
    ])


def market_action_keyboard(market_id: str, slug: Optional[str] = None) -> InlineKeyboardMarkup:
    """Build action keyboard for a market with clickable Polymarket link."""
    buttons = [
        [
            InlineKeyboardButton("📈 Alert: Price Above", callback_data=f"alert_above:{market_id}"),
            InlineKeyboardButton("📉 Alert: Price Below", callback_data=f"alert_below:{market_id}"),
        ],
        [
            InlineKeyboardButton("🔊 Alert: Volume Spike", callback_data=f"alert_volume:{market_id}"),
            InlineKeyboardButton("✅ Alert: Resolution", callback_data=f"alert_resolve:{market_id}"),
        ],
        [
            InlineKeyboardButton("💰 Buy YES", callback_data=f"trade_buy:yes:{market_id}"),
            InlineKeyboardButton("💰 Buy NO", callback_data=f"trade_buy:no:{market_id}"),
        ],
    ]
    
    # Add clickable Polymarket link if slug is available
    if slug:
        buttons.append([InlineKeyboardButton("🔗 Open on Polymarket", url=f"https://polymarket.com/event/{slug}")])
    else:
        buttons.append([InlineKeyboardButton("📜 View on Polymarket", callback_data=f"view_market:{market_id}")])
    
    buttons.append([InlineKeyboardButton("« Back to Menu", callback_data="main_menu")])
    
    return InlineKeyboardMarkup(buttons)


def outcome_keyboard(market_id: str, alert_type: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("YES", callback_data=f"outcome_yes:{alert_type}:{market_id}"),
            InlineKeyboardButton("NO", callback_data=f"outcome_no:{alert_type}:{market_id}"),
        ],
    ])


def alert_delete_keyboard(alert_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🗑 Delete Alert", callback_data=f"delete_alert:{alert_id}")],
    ])


def confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Confirm", callback_data=f"confirm:{action}"),
            InlineKeyboardButton("❌ Cancel", callback_data="cancel"),
        ],
    ])


# ---- New Filter & Pagination Keyboards ----

def search_filter_keyboard(
    query: str,
    current_sort: str = "volume",
    current_filter: Optional[str] = None,
    page: int = 1,
) -> InlineKeyboardMarkup:
    """Keyboard for search results with sorting and filtering options."""
    buttons = []

    # Sort row
    sort_buttons = []
    sort_options = [
        ("volume", "Vol"),
        ("liquidity", "Liq"),
        ("recent", "New"),
    ]
    for sort_val, sort_label in sort_options:
        prefix = "✅ " if current_sort == sort_val else ""
        sort_buttons.append(
            InlineKeyboardButton(
                f"{prefix}Sort: {sort_label}",
                callback_data=f"search_sort:{query}:{sort_val}:{current_filter or 'none'}:{page}",
            )
        )
    buttons.append(sort_buttons)

    # Filter row
    filter_buttons = []
    filter_options = [
        ("100k", "> $100K"),
        ("1m", "> $1M"),
        ("10m", "> $10M"),
    ]
    for filter_val, filter_label in filter_options:
        prefix = "✅ " if current_filter == filter_val else ""
        filter_buttons.append(
            InlineKeyboardButton(
                f"{prefix}{filter_label}",
                callback_data=f"search_filter:{query}:{current_sort}:{filter_val}:{page}",
            )
        )
    buttons.append(filter_buttons)

    # Pagination row
    page_buttons = [
        InlineKeyboardButton("← Prev", callback_data=f"search_page:{query}:{current_sort}:{current_filter or 'none'}:{page - 1}"),
        InlineKeyboardButton(f"Page {page}", callback_data="noop"),
        InlineKeyboardButton("Next →", callback_data=f"search_page:{query}:{current_sort}:{current_filter or 'none'}:{page + 1}"),
    ]
    buttons.append(page_buttons)

    # Back to menu
    buttons.append([InlineKeyboardButton("« Back to Menu", callback_data="main_menu")])

    return InlineKeyboardMarkup(buttons)


def trending_filter_keyboard(
    sort_by: str = "volume",
    limit: int = 10,
    page: int = 1,
    total_pages: int = 1,
) -> InlineKeyboardMarkup:
    """Keyboard for trending with sort and limit options."""
    buttons = []

    # Sort options
    sort_buttons = [
        InlineKeyboardButton(
            f"{'🔥 ' if sort_by == 'volume' else ''}Hot (Vol)",
            callback_data=f"trending_sort:volume:{limit}:{page}",
        ),
        InlineKeyboardButton(
            f"{'📈 ' if sort_by == 'movers' else ''}Movers",
            callback_data=f"trending_sort:movers:{limit}:{page}",
        ),
        InlineKeyboardButton(
            f"{'🆕 ' if sort_by == 'new' else ''}New",
            callback_data=f"trending_sort:new:{limit}:{page}",
        ),
        InlineKeyboardButton(
            f"{'💰 ' if sort_by == 'liquidity' else ''}Liquidity",
            callback_data=f"trending_sort:liquidity:{limit}:{page}",
        ),
    ]
    # Two rows of sort buttons
    buttons.append(sort_buttons[:2])
    buttons.append(sort_buttons[2:])

    # Limit options
    limit_buttons = [
        InlineKeyboardButton(
            f"{'✅ ' if limit == 10 else ''}10",
            callback_data=f"trending_limit:10:{sort_by}:{page}",
        ),
        InlineKeyboardButton(
            f"{'✅ ' if limit == 15 else ''}15",
            callback_data=f"trending_limit:15:{sort_by}:{page}",
        ),
        InlineKeyboardButton(
            f"{'✅ ' if limit == 25 else ''}25",
            callback_data=f"trending_limit:25:{sort_by}:{page}",
        ),
    ]
    buttons.append(limit_buttons)

    # Pagination
    if total_pages > 1:
        page_buttons = [
            InlineKeyboardButton("← Prev", callback_data=f"trending_page:{sort_by}:{limit}:{page - 1}"),
            InlineKeyboardButton(f"Page {page}/{total_pages}", callback_data="noop"),
            InlineKeyboardButton("Next →", callback_data=f"trending_page:{sort_by}:{limit}:{page + 1}"),
        ]
        buttons.append(page_buttons)

    # Back to menu
    buttons.append([InlineKeyboardButton("« Back to Menu", callback_data="main_menu")])

    return InlineKeyboardMarkup(buttons)


def pagination_keyboard(
    view_type: str,
    page: int,
    total_pages: int,
    extra_data: Optional[dict] = None,
) -> InlineKeyboardMarkup:
    """Generic pagination keyboard."""
    extra = ""
    if extra_data:
        extra = ":" + ":".join(f"{k}={v}" for k, v in extra_data.items())

    buttons = []
    nav_buttons = []

    if page > 1:
        nav_buttons.append(
            InlineKeyboardButton("← Prev", callback_data=f"page:{view_type}:{page - 1}{extra}")
        )

    nav_buttons.append(InlineKeyboardButton(f"Page {page}/{total_pages}", callback_data="noop"))

    if page < total_pages:
        nav_buttons.append(
            InlineKeyboardButton("Next →", callback_data=f"page:{view_type}:{page + 1}{extra}")
        )

    if nav_buttons:
        buttons.append(nav_buttons)

    buttons.append([InlineKeyboardButton("« Back to Menu", callback_data="main_menu")])

    return InlineKeyboardMarkup(buttons)


def categories_keyboard(tags: list[dict], page: int = 1, per_page: int = 9) -> InlineKeyboardMarkup:
    """Keyboard for browsing categories/tags."""
    buttons = []

    # Paginate tags
    start = (page - 1) * per_page
    end = start + per_page
    page_tags = tags[start:end]

    # Create grid of category buttons
    row = []
    for tag in page_tags:
        tag_id = tag.get("id", "")
        tag_name = tag.get("name", tag.get("slug", "Unknown"))
        row.append(
            InlineKeyboardButton(
                tag_name[:20],
                callback_data=f"category:{tag_id}",
            )
        )
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    # Pagination for categories
    total_pages = (len(tags) + per_page - 1) // per_page
    if total_pages > 1:
        page_buttons = [
            InlineKeyboardButton("← Prev", callback_data=f"categories_page:{page - 1}"),
            InlineKeyboardButton(f"Page {page}/{total_pages}", callback_data="noop"),
            InlineKeyboardButton("Next →", callback_data=f"categories_page:{page + 1}"),
        ]
        buttons.append(page_buttons)

    buttons.append([InlineKeyboardButton("« Back to Menu", callback_data="main_menu")])

    return InlineKeyboardMarkup(buttons)


def market_card_keyboard(market_id: str) -> InlineKeyboardMarkup:
    """Rich market action keyboard with more options."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔔 Set Alert", callback_data=f"alert_menu:{market_id}"),
            InlineKeyboardButton("📜 View", callback_data=f"view_market:{market_id}"),
        ],
        [
            InlineKeyboardButton("📈 Price Above", callback_data=f"alert_above:{market_id}"),
            InlineKeyboardButton("📉 Price Below", callback_data=f"alert_below:{market_id}"),
        ],
        [
            InlineKeyboardButton("🔊 Volume Spike", callback_data=f"alert_volume:{market_id}"),
            InlineKeyboardButton("✅ Resolution", callback_data=f"alert_resolve:{market_id}"),
        ],
        [InlineKeyboardButton("« Back", callback_data="back_to_results")],
    ])


def edge_commands_keyboard() -> InlineKeyboardMarkup:
    """Keyboard showing all edge-finding commands."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔥 /hot", callback_data="edge:hot")],
        [InlineKeyboardButton("📈 /movers", callback_data="edge:movers")],
        [InlineKeyboardButton("🆕 /new", callback_data="edge:new")],
        [InlineKeyboardButton("⏰ /closing", callback_data="edge:closing")],
        [InlineKeyboardButton("🐋 /whale", callback_data="edge:whale")],
        [InlineKeyboardButton("💎 /cheap", callback_data="edge:cheap")],
        [InlineKeyboardButton("💰 /bigmoney", callback_data="edge:bigmoney")],
        [InlineKeyboardButton("« Back to Menu", callback_data="main_menu")],
    ])
