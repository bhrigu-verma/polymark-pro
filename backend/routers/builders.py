from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.future import select
from sqlalchemy import func
from backend.database import get_db
from backend.models import User
from backend.config import get_settings

router = APIRouter(prefix="/builders", tags=["builders"])
settings = get_settings()

@router.get("/stats")
async def get_builder_stats():
    """Returns builder attribution stats (mock for now)."""
    # In a real app, this would query a 'trades' table where 'builder_key' matches settings.builder_key
    # Or query the Polymarket Builders API directly
    
    return {
        "builder_key": settings.builder_key[:6] + "..." if settings.builder_key else "NOT_SET",
        "total_volume": 0, # Placeholder
        "total_fees_earned": 0, # Placeholder
        "active_users": 0,
        "status": "active" if settings.builder_key else "pending_configuration"
    }

@router.get("/leaderboard")
async def get_builder_leaderboard():
    """Returns top volume traders on this builder integration."""
    # Mock
    return {
        "leaderboard": []
    }
