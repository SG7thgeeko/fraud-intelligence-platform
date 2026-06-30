"""shared/models/merchant.py — Merchant database ORM model."""
from __future__ import annotations

from sqlalchemy import Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Merchant(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "merchants"

    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=True)
    mcc_code: Mapped[str] = mapped_column(String(10), nullable=True)    # Merchant Category Code
    country: Mapped[str] = mapped_column(String(100), nullable=False, default="India")
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=False, default="LOW")  # LOW|MEDIUM|HIGH|CRITICAL
    is_blacklisted: Mapped[bool] = mapped_column(nullable=False, default=False)
    fraud_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    transactions: Mapped[list["Transaction"]] = relationship(  # noqa: F821
        "Transaction", back_populates="merchant", lazy="select"
    )
