"""Vacuum Hunter Game Service."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Hunter:
    id: str
    username: str
    points: int = 0
    streak: int = 0
    vacuums_filled: int = 0
    vacuums_detected: int = 0
    badges: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class VacuumHunterGame:
    """Gamification layer for liquidity vacuum hunting."""

    # Points configuration
    POINTS_PER_VACUUM_FILL = 10
    POINTS_PER_DETECTION = 5
    STREAK_BONUS_THRESHOLD = 5
    STREAK_MULTIPLIER = 2

    # Badge thresholds
    BADGE_THRESHOLDS = {
        "Eagle Eye": 5,  # 5 detections
        "Vacuum Shark": 100,  # 100 points
        "Diamond Hands": 50,  # 50 streak
        "First Responder": 3,  # First 3 fills
    }

    def __init__(self):
        self.hunters: dict[str, Hunter] = {}

    def register(self, user_id: str, username: str) -> Hunter:
        """Register a new hunter."""
        if user_id in self.hunters:
            return self.hunters[user_id]

        hunter = Hunter(id=user_id, username=username)
        self.hunters[user_id] = hunter
        logger.info(f"New hunter registered: {username}")
        return hunter

    def get_hunter(self, user_id: str) -> Optional[Hunter]:
        """Get hunter by ID."""
        return self.hunters.get(user_id)

    def record_vacuum_fill(self, user_id: str, is_consecutive: bool = False) -> dict:
        """Record when a user fills a vacuum."""
        if user_id not in self.hunters:
            return {"error": "User not registered"}

        hunter = self.hunters[user_id]

        # Calculate points
        multiplier = (
            self.STREAK_MULTIPLIER
            if is_consecutive and hunter.streak >= self.STREAK_BONUS_THRESHOLD
            else 1
        )
        points = self.POINTS_PER_VACUUM_FILL * multiplier

        hunter.points += points
        hunter.vacuums_filled += 1

        if is_consecutive:
            hunter.streak += 1
        else:
            hunter.streak = 0

        self._check_badges(hunter)

        return {
            "points_earned": points,
            "total_points": hunter.points,
            "streak": hunter.streak,
            "badges_earned": hunter.badges[-1:] if hunter.badges else [],
        }

    def record_vacuum_detection(self, user_id: str) -> dict:
        """Record when a user detects a vacuum."""
        if user_id not in self.hunters:
            return {"error": "User not registered"}

        hunter = self.hunters[user_id]
        hunter.points += self.POINTS_PER_DETECTION
        hunter.vacuums_detected += 1
        self._check_badges(hunter)

        return {
            "points_earned": self.POINTS_PER_DETECTION,
            "total_points": hunter.points,
        }

    def _check_badges(self, hunter: Hunter):
        """Check and award badges."""
        new_badges = []

        # Eagle Eye badge
        if (
            hunter.vacuums_detected >= self.BADGE_THRESHOLDS["Eagle Eye"]
            and "Eagle Eye" not in hunter.badges
        ):
            new_badges.append("Eagle Eye")

        # Vacuum Shark badge
        if (
            hunter.points >= self.BADGE_THRESHOLDS["Vacuum Shark"]
            and "Vacuum Shark" not in hunter.badges
        ):
            new_badges.append("Vacuum Shark")

        # Diamond Hands badge
        if (
            hunter.streak >= self.BADGE_THRESHOLDS["Diamond Hands"]
            and "Diamond Hands" not in hunter.badges
        ):
            new_badges.append("Diamond Hands")

        # First Responder badge
        if (
            hunter.vacuums_filled >= self.BADGE_THRESHOLDS["First Responder"]
            and "First Responder" not in hunter.badges
        ):
            new_badges.append("First Responder")

        hunter.badges.extend(new_badges)

    def get_leaderboard(self, limit: int = 10) -> list[dict]:
        """Get top hunters leaderboard."""
        sorted_hunters = sorted(
            self.hunters.values(), key=lambda h: h.points, reverse=True
        )

        return [
            {
                "rank": i + 1,
                "user_id": h.id,
                "username": h.username,
                "points": h.points,
                "streak": h.streak,
                "vacuums_filled": h.vacuums_filled,
                "badges": h.badges,
            }
            for i, h in enumerate(sorted_hunters[:limit])
        ]

    def get_user_stats(self, user_id: str) -> Optional[dict]:
        """Get detailed stats for a user."""
        hunter = self.hunters.get(user_id)
        if not hunter:
            return None

        # Calculate rank
        sorted_hunters = sorted(
            self.hunters.values(), key=lambda h: h.points, reverse=True
        )
        rank = next((i + 1 for i, h in enumerate(sorted_hunters) if h.id == user_id), 0)

        return {
            "user_id": hunter.id,
            "username": hunter.username,
            "points": hunter.points,
            "rank": rank,
            "streak": hunter.streak,
            "vacuums_filled": hunter.vacuums_filled,
            "vacuums_detected": hunter.vacuums_detected,
            "badges": hunter.badges,
            "member_since": hunter.created_at.isoformat(),
        }


# Global game instance
vacuum_hunter_game = VacuumHunterGame()
