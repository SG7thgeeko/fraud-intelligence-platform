"""
shared/models/customer.py
Customer Information File (CIF) ORM model.
Contains PII — never returned raw from API endpoints.
PII columns are masked by pii_sanitizer before LLM or external exposure.
"""
from __future__ import annotations

from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Customer(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "customers"

    # --- Identification ---
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    date_of_birth: Mapped[str] = mapped_column(String(20), nullable=True)

    # --- PII Documents (RESTRICTED classification) ---
    pan: Mapped[str] = mapped_column(String(10), nullable=True)
    aadhaar: Mapped[str] = mapped_column(String(20), nullable=True)
    passport: Mapped[str] = mapped_column(String(20), nullable=True)

    # --- Address ---
    address_line1: Mapped[str] = mapped_column(String(300), nullable=True)
    address_city: Mapped[str] = mapped_column(String(100), nullable=True)
    address_state: Mapped[str] = mapped_column(String(100), nullable=True)
    address_pincode: Mapped[str] = mapped_column(String(10), nullable=True)
    address_country: Mapped[str] = mapped_column(String(100), nullable=True, default="India")

    # --- Banking (CONFIDENTIAL classification) ---
    account_number: Mapped[str] = mapped_column(String(30), nullable=True)
    ifsc: Mapped[str] = mapped_column(String(15), nullable=True)
    upi_id: Mapped[str] = mapped_column(String(100), nullable=True)
    card_number: Mapped[str] = mapped_column(String(20), nullable=True)

    # --- Risk Profile ---
    risk_category: Mapped[str] = mapped_column(String(20), nullable=False, default="LOW")  # LOW | MEDIUM | HIGH
    occupation: Mapped[str] = mapped_column(String(100), nullable=True)
    income_band: Mapped[str] = mapped_column(String(50), nullable=True)   # e.g., "5L-10L"
    previous_fraud_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kyc_status: Mapped[str] = mapped_column(String(20), nullable=False, default="VERIFIED")  # VERIFIED | PENDING | REJECTED

    # --- Relationships ---
    transactions: Mapped[list["Transaction"]] = relationship(  # noqa: F821
        "Transaction", back_populates="customer", lazy="select"
    )
    devices: Mapped[list["Device"]] = relationship(  # noqa: F821
        "Device", back_populates="customer", lazy="select"
    )
    disputes: Mapped[list["Dispute"]] = relationship(  # noqa: F821
        "Dispute", back_populates="customer", lazy="select"
    )

    def __repr__(self) -> str:
        return f"<Customer id={self.id} risk={self.risk_category}>"
