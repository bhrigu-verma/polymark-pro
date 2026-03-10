from sqlalchemy import (
    Column, Integer, BigInteger, String, Numeric, Boolean, DateTime, ForeignKey,
    CheckConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship
from datetime import datetime, timezone


def _utcnow():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(255))
    tier = Column(String(20), default="free")
    stripe_customer_id = Column(String(255))
    stripe_subscription_id = Column(String(255))
    wallet_address = Column(String(255))
    encrypted_private_key = Column(String(1024))  # Encrypted private key for trading
    created_at = Column(DateTime(timezone=True), default=_utcnow)
    updated_at = Column(DateTime(timezone=True), default=_utcnow)

    alerts = relationship("Alert", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("tier IN ('free', 'pro', 'enterprise')", name="ck_user_tier"),
    )


class Market(Base):
    __tablename__ = "markets"

    id = Column(String(255), primary_key=True)
    question = Column(String, nullable=False)
    slug = Column(String(512))
    outcome_yes_price = Column(Numeric(10, 4))
    outcome_no_price = Column(Numeric(10, 4))
    volume = Column(Numeric(20, 2))
    end_date = Column(DateTime(timezone=True))
    resolved = Column(Boolean, default=False)
    last_fetched_at = Column(DateTime(timezone=True), default=_utcnow)

    alerts = relationship("Alert", back_populates="market")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    market_id = Column(String(255), ForeignKey("markets.id", ondelete="CASCADE"), nullable=False)
    alert_type = Column(String(30), nullable=False)
    outcome = Column(String(10), default="yes")
    target_value = Column(Numeric(10, 4))
    triggered = Column(Boolean, default=False)
    triggered_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=_utcnow)

    user = relationship("User", back_populates="alerts")
    market = relationship("Market", back_populates="alerts")

    __table_args__ = (
        CheckConstraint(
            "alert_type IN ('price_above', 'price_below', 'volume_spike', 'resolution')",
            name="ck_alert_type",
        ),
        CheckConstraint("outcome IN ('yes', 'no')", name="ck_alert_outcome"),
    )
