"""shared/models/blacklist.py — IP and merchant blacklist ORM model."""
from __future__ import annotations

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Blacklist(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "blacklists"

    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # IP | MERCHANT | CARD | DEVICE
    value: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="HIGH")  # LOW | MEDIUM | HIGH | CRITICAL
    source: Mapped[str] = mapped_column(String(100), nullable=True)  # e.g., "RBI_ALERT" | "INTERNAL"
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)
