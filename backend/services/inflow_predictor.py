"""AI Inflow Prediction Service."""
import logging
from collections import deque
from decimal import Decimal
from typing import Optional
from dataclasses import dataclass
import numpy as np
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class InflowPrediction:
    predicted_inflow: float
    confidence: float  # 0-1
    direction: str  # increasing, decreasing, stable
    horizon_minutes: int
    timestamp: datetime


class InflowPredictor:
    """Predict liquidity inflow based on historical volume patterns."""

    def __init__(self, lookback: int = 20):
        self.lookback = lookback
        self.volume_history = deque(maxlen=lookback)
        # Weighted average gives more weight to recent data
        self.model_weights = np.array([0.3, 0.25, 0.2, 0.15, 0.1])

    def add_volume(self, volume: float):
        """Add a volume data point."""
        self.volume_history.append(volume)

    def get_trend(self) -> float:
        """Calculate current volume trend."""
        if len(self.volume_history) < 3:
            return 0.0
        recent = list(self.volume_history)[-5:]
        return float(np.mean(np.diff(recent)))

    def predict_inflow(self, horizon: int = 15) -> Optional[InflowPrediction]:
        """Predict future inflow volume."""
        if len(self.volume_history) < 5:
            return None

        # Calculate weighted average of recent volumes
        recent = np.array(list(self.volume_history)[-5:])
        weighted_avg = float(np.dot(recent, self.model_weights))

        # Calculate trend
        trend = self.get_trend()

        # Predict: weighted average + trend adjustment
        # Scale trend by horizon (longer horizon = more uncertainty)
        trend_factor = 0.5 if horizon <= 15 else 0.3
        predicted = weighted_avg + (trend * trend_factor)

        # Confidence based on data quality
        confidence = min(0.95, 0.5 + (len(self.volume_history) / self.lookback))

        # Direction
        if abs(trend) < 10:
            direction = "stable"
        elif trend > 0:
            direction = "increasing"
        else:
            direction = "decreasing"

        return InflowPrediction(
            predicted_inflow=round(predicted, 2),
            confidence=round(confidence, 2),
            direction=direction,
            horizon_minutes=horizon,
            timestamp=datetime.now(timezone.utc),
        )

    def get_volume_stats(self) -> dict:
        """Get current volume statistics."""
        if not self.volume_history:
            return {"count": 0, "mean": 0, "std": 0, "min": 0, "max": 0}

        data = np.array(list(self.volume_history))
        return {
            "count": len(data),
            "mean": round(float(np.mean(data)), 2),
            "std": round(float(np.std(data)), 2),
            "min": round(float(np.min(data)), 2),
            "max": round(float(np.max(data)), 2),
        }


# Global predictor instance
inflow_predictor = InflowPredictor()
