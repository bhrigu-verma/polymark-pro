from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from backend.services.wallet import WalletService
from backend.services.trading import TradingService
from backend.models import User
from sqlalchemy.future import select
from backend.config import get_settings
from backend.database import get_db

settings = get_settings()

# States for conversation
SELECT_ACTION, ENTER_AMOUNT, CONFIRM_TRADE = range(3)

async def wallet_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays the wallet menu."""
    user = update.effective_user
    
    async for db in get_db():
        stmt = select(User).where(User.telegram_id == user.id)
        result = await db.execute(stmt)
        db_user = result.scalar_one_or_none()
        
        if not db_user:
            await update.message.reply_text("Please start the bot with /start first.")
            return

        if not db_user.wallet_address:
            # Offer to create or connect
            keyboard = [
                [InlineKeyboardButton("🆕 Create New Wallet", callback_data="wallet_create")],
                [InlineKeyboardButton("🔗 Connect Existing (Private Key)", callback_data="wallet_connect")]
            ]
            await update.message.reply_text(
                "You don't have a wallet connected yet. To trade on Polymarket, you need a Polygon wallet.",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            # Show wallet info
            msg = (
                f"👛 **Your Wallet**\n"
                f"`{db_user.wallet_address}`\n\n"
                f"Use this address to deposit USDC (Polygon) for trading.\n"
                f"You can export your private key in Settings."
            )
            keyboard = [
                [InlineKeyboardButton("💰 Check Balance", callback_data="wallet_balance")],
                [InlineKeyboardButton("⚙️ Settings", callback_data="wallet_settings")]
            ]
            await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def create_wallet_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Creates a new wallet for the user."""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    
    # Generate wallet
    wallet_data = WalletService.generate_wallet()
    encrypted_key = WalletService.encrypt_private_key(wallet_data["private_key"])
    address = wallet_data["address"]
    
    # Save to DB
    async for db in get_db():
        stmt = select(User).where(User.telegram_id == user.id)
        result = await db.execute(stmt)
        db_user = result.scalar_one_or_none()
        
        if db_user:
            db_user.wallet_address = address
            db_user.encrypted_private_key = encrypted_key
            await db.commit()
            
    await query.edit_message_text(
        f"✅ Wallet Created!\n\n"
        f"Address: `{address}`\n\n"
        f"**IMPORTANT**: Save your private key securely (shown only once):\n"
        f"`{wallet_data['private_key']}`\n\n"
        f"Please deposit USDC (Polygon) to this address to start trading.",
        parse_mode="Markdown"
    )

async def buy_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Initiates a buy order flow from /buy command."""
    if not context.args:
        await update.message.reply_text("Usage: /buy <market_id> <outcome> [amount]")
        return
    
    market_id = context.args[0]
    outcome = context.args[1].lower() if len(context.args) > 1 else None
    
    # Ideally fetch market to validate
    # For now, just prompt for confirmation/amount if missing
    context.user_data["trade_state"] = {"action": "buy", "market_id": market_id, "outcome": outcome}
    context.user_data["awaiting_trade_amount"] = True
    await update.message.reply_text(f"How much to buy? (USDC amount)")

async def buy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles buy button click from market card."""
    query = update.callback_query
    await query.answer()
    
    parts = query.data.split(":")
    outcome = parts[1]
    market_id = parts[2]
    
    context.user_data["trade_state"] = {"action": "buy", "market_id": market_id, "outcome": outcome}
    context.user_data["awaiting_trade_amount"] = True
    
    await query.edit_message_text(f"💰 Buying {outcome.upper()} for Market {market_id[-6:]}...\n\nEnter amount in USDC:")

async def trade_amount_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process trade amount input."""
    try:
        amount = float(update.message.text.strip().replace("$", ""))
    except ValueError:
        await update.message.reply_text("Invalid amount. Please enter a number.")
        return
        
    state = context.user_data.get("trade_state")
    if not state:
        return
        
    # Proceed to execution (mock for now or call TradingService)
    # Check wallet balance, approve allowance if needed, etc.
    
    # For Builders/Gasless phase, we trigger the Relayer here if enabled
    use_relayer = settings.enable_gasless_trading
    
    msg = (
        f"✅ Order Prepared (Simulation)\n"
        f"Action: {state['action'].upper()} {state['outcome'].upper()}\n"
        f"Amount: ${amount}\n"
        f"Gasless: {'Yes' if use_relayer else 'No'}\n\n"
        f"Confirm?"
    )
    keyboard = [
        [InlineKeyboardButton("✅ Confirm", callback_data="trade_confirm")],
        [InlineKeyboardButton("❌ Cancel", callback_data="trade_cancel")]
    ]
    context.user_data["pending_trade"] = {**state, "amount": amount}
    context.user_data.pop("trade_state")
    context.user_data.pop("awaiting_trade_amount")
    
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))
