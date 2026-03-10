"""Toxicity Shield - Risk Management Service."""
import logging
from decimal import Decimal
from typing import Optional
from dataclasses import dataclass
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class ToxicityReport:
    market_id: str
    toxicity_score: int  # 0-100
    risk_level: str  # SAFE, CAUTION, WARNING, CRITICAL
    should_pause: bool
    factors: list[str]
    timestamp: datetime


class ToxicityShield:
    """Detect and filter toxic order flow."""

    def __init__(
        self,
        threshold: int = 30,
        size_threshold: float = 10000.0,
        frequency_threshold: int = 100,
    ):
        self.threshold = threshold
        self.size_threshold = Decimal(str(size_threshold))
        self.frequency_threshold = frequency_threshold

    def calculate_toxicity(self, order_flow: dict) -> int:
        """Calculate toxicity score (0-100) for an order flow."""
        score = 0
        factors = []

        flow_size = Decimal(str(order_flow.get("size", 0)))
        flow_frequency = order_flow.get("frequency", 0)
        is_circular = order_flow.get("circular", False)
        unique_addresses = order_flow.get("unique_addresses", 10)
        avg_order_size = order_flow.get("avg_order_size", 0)

        # Size-based risk
        if flow_size > self.size_threshold * 2:
            score += 30
            factors.append("very_large_flow")
        elif flow_size > self.size_threshold:
            score += 20
            factors.append("large_flow")

        # Frequency-based risk
        if flow_frequency > self.frequency_threshold * 2:
            score += 35
            factors.append("high_frequency")
        elif flow_frequency > self.frequency_threshold:
            score += 25
            factors.append("elevated_frequency")

        # Circular flow (wash trading indicator)
        if is_circular:
            score += 50
            factors.append("circular_flow")

        # Low address diversity
        if unique_addresses < 5:
            score += 20
            factors.append("low_diversity")
        elif unique_addresses < 10:
            score += 10
            factors.append("medium_diversity")

        # Unusual order size pattern
        if avg_order_size > 1000 and flow_frequency > 50:
            score += 15
            factors.append("unusual_order_pattern")

        return min(100, score)

    def get_risk_level(self, toxicity: int) -> str:
        """Convert toxicity score to risk level."""
        if toxicity < 20:
            return "SAFE"
        elif toxicity < 40:
            return "CAUTION"
        elif toxicity < 70:
            return "WARNING"
        else:
            return "CRITICAL"

    def should_pause(self, market_id: str, order_flow: dict) -> bool:
        """Determine if trading should pause for a market."""
        toxicity = self.calculate_toxicity(order_flow)
        return toxicity > self.threshold

    def analyze_market(
        self, market_id: str, order_flow: dict
    ) -> ToxicityReport:
        """Full analysis of a market's toxicity."""
        toxicity = self.calculate_toxicity(order_flow)
        risk_level = self.get_risk_level(toxicity)
        should_pause = self.should_pause(market_id, order_flow)
        factors = (
            []
        )  # Would be populated from calculate_toxicity in full implementation

        return ToxicityReport(
            market_id=market_id,
            toxicity_score=toxicity,
            risk_level=risk_level,
            should_pause=should_pause,
            factors=factors,
            timestamp=datetime.now(timezone.utc),
        )

    def get_recommended_action(self, toxicity: int) -> str:
        """Get recommended action based on toxicity score."""
        if toxicity < 20:
            return "proceed"
        elif toxicity < 40:
            return "proceed_with_caution"
        elif toxicity < 60:
            return "reduce_position_size"
        elif toxicity < 80:
            return "minimal_exposure"
        else:
            return "pause_trading"


toxicity_shield = ToxicityShield()
