"""Liquidity Vacuum Detection Service."""
import logging
from decimal import Decimal
from typing import Optional
from dataclasses import dataclass
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class VacuumAlert:
    market_id: str
    question: str
    yes_price: Decimal
    no_price: Decimal
    spread: Decimal
    depth: Optional[Decimal]
    severity: str  # low, medium, high, critical
    timestamp: datetime


class VacuumDetector:
    """Detect liquidity vacuums based on spread and depth thresholds."""

    def __init__(
        self,
        spread_threshold: float = 0.03,
        depth_threshold: float = 1000.0,
    ):
        self.spread_threshold = Decimal(str(spread_threshold))
        self.depth_threshold = Decimal(str(depth_threshold))

    def calculate_spread(self, yes_price: Decimal, no_price: Decimal) -> Decimal:
        """Calculate spread as decimal (e.g., 0.05 = 5%)."""
        return abs(yes_price - no_price)

    def calculate_mid_price(self, yes_price: Decimal, no_price: Decimal) -> Decimal:
        """Calculate mid price."""
        return (yes_price + no_price) / 2

    def detect_vacuum(
        self,
        market_id: str,
        question: str,
        yes_price: Decimal,
        no_price: Decimal,
        volume: Optional[Decimal] = None,
    ) -> Optional[VacuumAlert]:
        """Detect if market has a liquidity vacuum."""
        spread = self.calculate_spread(yes_price, no_price)

        if spread < self.spread_threshold:
            return None

        # Determine severity
        if spread >= 0.20:
            severity = "critical"
        elif spread >= 0.10:
            severity = "high"
        elif spread >= 0.05:
            severity = "medium"
        else:
            severity = "low"

        # Estimate depth from volume (rough proxy)
        depth = None
        if volume is not None:
            depth = volume / 1000  # Rough estimate

        return VacuumAlert(
            market_id=market_id,
            question=question,
            yes_price=yes_price,
            no_price=no_price,
            spread=spread,
            depth=depth,
            severity=severity,
            timestamp=datetime.now(timezone.utc),
        )

    def get_vacuum_opportunity_score(self, vacuum: VacuumAlert) -> float:
        """Calculate opportunity score (0-100) for a vacuum."""
        base_score = float(vacuum.spread) * 100  # Spread contributes most

        # Adjust by severity
        severity_multipliers = {
            "critical": 1.5,
            "high": 1.2,
            "medium": 1.0,
            "low": 0.8,
        }
        multiplier = severity_multipliers.get(vacuum.severity, 1.0)

        # Adjust by depth if available
        if vacuum.depth is not None and vacuum.depth < 100:
            multiplier *= 1.3

        return min(100, base_score * multiplier)


vacuum_detector = VacuumDetector()
