"""
shared/models/device.py
Device intelligence model — tracks device metadata and trust scoring.
"""
from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Device(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "devices"

    device_fingerprint: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Device attributes
    os: Mapped[str] = mapped_column(String(100), nullable=True)
    browser: Mapped[str] = mapped_column(String(100), nullable=True)
    device_type: Mapped[str] = mapped_column(String(50), nullable=True)  # MOBILE | DESKTOP | TABLET

    # Network attributes
    ip_address: Mapped[str] = mapped_column(String(50), nullable=True)
    ip_country: Mapped[str] = mapped_column(String(100), nullable=True)
    ip_city: Mapped[str] = mapped_column(String(100), nullable=True)
    is_vpn: Mapped[bool] = mapped_column(nullable=False, default=False)
    is_tor: Mapped[bool] = mapped_column(nullable=False, default=False)
    is_proxy: Mapped[bool] = mapped_column(nullable=False, default=False)

    # Security posture
    is_rooted: Mapped[bool] = mapped_column(nullable=False, default=False)
    is_emulator: Mapped[bool] = mapped_column(nullable=False, default=False)

    # Trust score — computed from all attributes (0.0 = untrusted, 1.0 = fully trusted)
    trust_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    # Historical IP addresses used by this device
    ip_history: Mapped[list] = mapped_column(JSON, nullable=True, default=list)

    # Transaction velocity — transactions in last 24h from this device
    tx_velocity_24h: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="devices")  # noqa: F821

    def __repr__(self) -> str:
        return f"<Device fingerprint={self.device_fingerprint[:16]}... trust={self.trust_score}>"
