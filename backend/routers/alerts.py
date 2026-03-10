"""Alert CRUD router."""
from __future__ import annotations
from typing import Optional, Union
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.models import Alert, User, Market
from backend.config import get_settings
from pydantic import BaseModel

settings = get_settings()
router = APIRouter(prefix="/alerts", tags=["alerts"])


class AlertCreate(BaseModel):
    telegram_id: int
    market_id: str
    alert_type: str  # price_above, price_below, volume_spike, resolution
    outcome: str = "yes"
    target_value: Optional[float] = None


class AlertResponse(BaseModel):
    id: int
    market_id: str
    market_question: Optional[str] = None
    alert_type: str
    outcome: str
    target_value: Optional[float]
    triggered: bool


@router.post("/", response_model=AlertResponse)
async def create_alert(payload: AlertCreate, db: AsyncSession = Depends(get_db)):
    # Find user
    result = await db.execute(select(User).where(User.telegram_id == payload.telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found. Start the bot first with /start.")

    # Enforce free tier limits
    if user.tier == "free":
        count_result = await db.execute(
            select(func.count(Alert.id)).where(
                Alert.user_id == user.id, Alert.triggered == False
            )
        )
        active_count = count_result.scalar()
        if active_count >= settings.free_alert_limit:
            raise HTTPException(
                status_code=403,
                detail=f"Free tier limit: {settings.free_alert_limit} active alerts. Upgrade to Pro for unlimited!",
            )

    # Verify market exists in cache
    result = await db.execute(select(Market).where(Market.id == payload.market_id))
    market = result.scalar_one_or_none()
    if not market:
        raise HTTPException(status_code=404, detail="Market not found. Try searching again.")

    alert = Alert(
        user_id=user.id,
        market_id=payload.market_id,
        alert_type=payload.alert_type,
        outcome=payload.outcome,
        target_value=payload.target_value,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    return AlertResponse(
        id=alert.id,
        market_id=alert.market_id,
        market_question=market.question,
        alert_type=alert.alert_type,
        outcome=alert.outcome,
        target_value=float(alert.target_value) if alert.target_value else None,
        triggered=alert.triggered,
    )


@router.get("/user/{telegram_id}", response_model=list[AlertResponse])
async def list_user_alerts(telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = await db.execute(
        select(Alert, Market.question)
        .join(Market, Alert.market_id == Market.id)
        .where(Alert.user_id == user.id, Alert.triggered == False)
        .order_by(Alert.created_at.desc())
    )
    rows = result.all()
    return [
        AlertResponse(
            id=a.id, market_id=a.market_id, market_question=q,
            alert_type=a.alert_type, outcome=a.outcome,
            target_value=float(a.target_value) if a.target_value else None,
            triggered=a.triggered,
        )
        for a, q in rows
    ]


@router.delete("/{alert_id}")
async def delete_alert(alert_id: int, telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    await db.delete(alert)
    await db.commit()
    return {"status": "deleted"}
