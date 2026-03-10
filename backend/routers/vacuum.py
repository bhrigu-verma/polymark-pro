"""Liquidity Vacuum API Router."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from decimal import Decimal

from backend.services.vacuum import vacuum_detector
from backend.services.inflow_predictor import inflow_predictor
from backend.services.toxicity_shield import toxicity_shield
from backend.services.vacuum_hunter import vacuum_hunter_game
from backend.services.cross_chain import cross_chain_arb

router = APIRouter(prefix="/vacuum", tags=["vacuum"])


# ==================== Spread Scalper ====================

class SpreadAlertRequest(BaseModel):
    market_id: str
    question: str
    yes_price: float
    no_price: float
    volume: Optional[float] = None


class SpreadAlertResponse(BaseModel):
    market_id: str
    question: str
    yes_price: float
    no_price: float
    spread: float
    severity: str
    opportunity_score: float
    mid_price: float


def _extract_prices(market: dict) -> tuple[Optional[float], Optional[float]]:
    """Extract yes/no prices from Polymarket API response."""
    try:
        prices_str = market.get("outcomePrices", "")
        if isinstance(prices_str, str) and prices_str:
            import json
            prices = json.loads(prices_str)
            if len(prices) >= 2:
                return float(prices[0]), float(prices[1])
    except (json.JSONDecodeError, IndexError, KeyError, TypeError):
        pass

    # Fallback to bestBid/bestAsk
    best_bid = market.get("bestBid")
    best_ask = market.get("bestAsk")
    if best_bid and best_ask:
        return float(best_bid), float(best_ask)

    return None, None


@router.post("/detect", response_model=SpreadAlertResponse)
async def detect_vacuum(request: SpreadAlertRequest):
    """Detect if a market has a liquidity vacuum."""
    yes = Decimal(str(request.yes_price))
    no = Decimal(str(request.no_price))
    volume = Decimal(str(request.volume)) if request.volume else None

    vacuum = vacuum_detector.detect_vacuum(
        market_id=request.market_id,
        question=request.question,
        yes_price=yes,
        no_price=no,
        volume=volume,
    )

    if not vacuum:
        raise HTTPException(status_code=200, detail="No vacuum detected")

    score = vacuum_detector.get_vacuum_opportunity_score(vacuum)

    return SpreadAlertResponse(
        market_id=vacuum.market_id,
        question=vacuum.question,
        yes_price=float(vacuum.yes_price),
        no_price=float(vacuum.no_price),
        spread=float(vacuum.spread),
        severity=vacuum.severity,
        opportunity_score=score,
        mid_price=float(vacuum_detector.calculate_mid_price(vacuum.yes_price, vacuum.no_price)),
    )


@router.get("/markets")
async def scan_markets(limit: int = 50, min_volume: float = 1000):
    """Scan markets for vacuums from real Polymarket API."""
    from backend.services.polymarket import polymarket_client

    # Get active markets with some volume
    markets = await polymarket_client.get_markets_filtered(
        volume_min=min_volume,
        limit=limit,
        active=True,
        closed=False,
    )

    vacuums = []

    for market in markets:
        try:
            yes_price, no_price = _extract_prices(market)

            if yes_price is None or no_price is None:
                continue

            volume = float(market.get("volumeNum", 0) or 0)
            if volume < min_volume:
                continue

            vacuum = vacuum_detector.detect_vacuum(
                market_id=market.get("id", ""),
                question=market.get("question", "Unknown"),
                yes_price=Decimal(str(yes_price)),
                no_price=Decimal(str(no_price)),
                volume=Decimal(str(volume)),
            )

            if vacuum:
                vacuums.append({
                    "market_id": vacuum.market_id,
                    "question": vacuum.question,
                    "yes_price": float(vacuum.yes_price),
                    "no_price": float(vacuum.no_price),
                    "spread": float(vacuum.spread),
                    "severity": vacuum.severity,
                    "volume": volume,
                    "score": vacuum_detector.get_vacuum_opportunity_score(vacuum),
                })
        except Exception:
            continue

    return {"vacuums_found": len(vacuums), "vacuums": vacuums}


# ==================== AI Inflow Predictor ====================

class VolumeUpdateRequest(BaseModel):
    volume: float


@router.post("/predictor/volume")
async def update_volume(request: VolumeUpdateRequest):
    """Add volume data point for prediction."""
    inflow_predictor.add_volume(request.volume)
    stats = inflow_predictor.get_volume_stats()
    return {"status": "updated", "stats": stats}


@router.get("/predictor/predict")
async def get_prediction(horizon: int = 15):
    """Get inflow prediction."""
    prediction = inflow_predictor.predict_inflow(horizon=horizon)

    if not prediction:
        return {
            "error": "Insufficient data",
            "required_data_points": 5,
            "current_data_points": len(inflow_predictor.volume_history),
        }

    return {
        "predicted_inflow": prediction.predicted_inflow,
        "confidence": prediction.confidence,
        "direction": prediction.direction,
        "horizon_minutes": prediction.horizon_minutes,
    }


@router.get("/predictor/stats")
async def get_predictor_stats():
    """Get volume statistics."""
    return inflow_predictor.get_volume_stats()


# ==================== Toxicity Shield ====================

class ToxicityRequest(BaseModel):
    market_id: str
    flow_size: float
    flow_frequency: int
    circular: bool = False
    unique_addresses: int = 10
    avg_order_size: float = 0


@router.post("/toxicity/analyze")
async def analyze_toxicity(request: ToxicityRequest):
    """Analyze toxicity of order flow."""
    order_flow = {
        "size": request.flow_size,
        "frequency": request.flow_frequency,
        "circular": request.circular,
        "unique_addresses": request.unique_addresses,
        "avg_order_size": request.avg_order_size,
    }

    toxicity = toxicity_shield.calculate_toxicity(order_flow)
    risk_level = toxicity_shield.get_risk_level(toxicity)
    should_pause = toxicity_shield.should_pause(request.market_id, order_flow)
    action = toxicity_shield.get_recommended_action(toxicity)

    return {
        "market_id": request.market_id,
        "toxicity_score": toxicity,
        "risk_level": risk_level,
        "should_pause": should_pause,
        "recommended_action": action,
    }


# ==================== Vacuum Hunter Game ====================

class RegisterRequest(BaseModel):
    user_id: str
    username: str


class VacuumFillRequest(BaseModel):
    user_id: str
    is_consecutive: bool = False


@router.post("/game/register")
async def register_hunter(request: RegisterRequest):
    """Register a new hunter."""
    hunter = vacuum_hunter_game.register(request.user_id, request.username)
    return {
        "user_id": hunter.id,
        "username": hunter.username,
        "points": hunter.points,
        "streak": hunter.streak,
    }


@router.post("/game/fill")
async def record_fill(request: VacuumFillRequest):
    """Record vacuum fill."""
    result = vacuum_hunter_game.record_vacuum_fill(
        request.user_id, request.is_consecutive
    )
    return result


@router.post("/game/detect")
async def record_detection(user_id: str):
    """Record vacuum detection."""
    result = vacuum_hunter_game.record_vacuum_detection(user_id)
    return result


@router.get("/game/leaderboard")
async def get_leaderboard(limit: int = 10):
    """Get hunter leaderboard."""
    return {"leaderboard": vacuum_hunter_game.get_leaderboard(limit=limit)}


@router.get("/game/stats/{user_id}")
async def get_user_stats(user_id: str):
    """Get user stats."""
    stats = vacuum_hunter_game.get_user_stats(user_id)
    if not stats:
        raise HTTPException(status_code=404, detail="User not found")
    return stats


# ==================== Cross-Chain Arbitrage ====================

@router.get("/arbitrage/opportunities")
async def get_arbitrage_opportunities(size: float = 100):
    """Get cross-chain arbitrage opportunities."""
    opportunities = cross_chain_arb.find_opportunities(Decimal(str(size)))

    return {
        "opportunities": [
            {
                "buy_chain": opp.buy_chain,
                "sell_chain": opp.sell_chain,
                "buy_price": float(opp.buy_price),
                "sell_price": float(opp.sell_price),
                "gross_profit": float(opp.gross_profit),
                "total_costs": float(opp.total_costs),
                "net_profit": float(opp.net_profit),
                "roi_percent": float(opp.roi_percent),
                "bridge_time_min": opp.bridge_time_min,
                "confidence": opp.confidence,
            }
            for opp in opportunities
        ]
    }


@router.get("/arbitrage/best")
async def get_best_arbitrage(size: float = 100):
    """Get best arbitrage opportunity."""
    opp = cross_chain_arb.get_best_opportunity(Decimal(str(size)))

    if not opp:
        return {"message": "No profitable opportunities found"}

    return {
        "buy_chain": opp.buy_chain,
        "sell_chain": opp.sell_chain,
        "buy_price": float(opp.buy_price),
        "sell_price": float(opp.sell_price),
        "net_profit": float(opp.net_profit),
        "roi_percent": float(opp.roi_percent),
        "confidence": opp.confidence,
    }


@router.get("/arbitrage/quotes")
async def get_chain_quotes():
    """Get current quotes from all chains."""
    quotes = cross_chain_arb.get_quotes()

    return {
        "quotes": [
            {
                "chain": q.chain,
                "price_yes": float(q.price_yes),
                "price_no": float(q.price_no),
                "gas_cost": float(q.gas_cost),
                "bridge_time_min": q.bridge_time_min,
                "spread": float(cross_chain_arb.calculate_spread(q)),
            }
            for q in quotes
        ]
    }
