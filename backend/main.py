"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from backend.config import get_settings
from backend.routers import alerts, users, vacuum, builders
from backend.services.poller import poll_and_check_alerts
from backend.services.polymarket import polymarket_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    scheduler.add_job(
        poll_and_check_alerts,
        "interval",
        seconds=settings.poll_interval_seconds,
        id="price_poller",
    )
    scheduler.start()
    logger.info(f"Price poller started (every {settings.poll_interval_seconds}s)")
    yield
    # Shutdown
    scheduler.shutdown()
    await polymarket_client.close()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Liquidity Vacuum Detector",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(users.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(vacuum.router, prefix="/api")
app.include_router(builders.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}
