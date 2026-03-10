from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str

    # Database
    database_url: str  # postgresql+asyncpg://user:pass@host:port/db

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Polymarket
    polymarket_api_url: str = "https://gamma-api.polymarket.com"
    clob_api_url: str = "https://clob.polymarket.com"

    # Stripe
    stripe_api_key: str = ""
    stripe_webhook_secret: str = ""

    # Polymarket Builders & Trading
    # Your unique Builder ID from builders.polymarket.com
    builder_key: str = ""
    # Proxy Wallet for gasless trading
    polymarket_proxy_address: str = "0x0000000000000000000000000000000000000000" 
    # Enable gasless meta-transactions via Relayer
    enable_gasless_trading: bool = True


    # App
    poll_interval_seconds: int = 30
    free_alert_limit: int = 3
    free_market_limit: int = 5
    pro_price_cents: int = 999  # $9.99

    model_config = {"env_file": ".env"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
