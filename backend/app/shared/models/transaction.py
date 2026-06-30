"""
shared/models/transaction.py
Transaction ORM model — the primary entity in the fraud detection pipeline.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Transaction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "transactions"

    # --- Core Transaction Data ---
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    merchant_id: Mapped[str] = mapped_column(String(36), ForeignKey("merchants.id", ondelete="SET NULL"), nullable=True)
    device_id: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    transaction_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(50), nullable=False)  # UPI | CARD | NETBANKING | WALLET

    # --- Network & Location ---
    ip_address: Mapped[str] = mapped_column(String(50), nullable=True)
    location_country: Mapped[str] = mapped_column(String(100), nullable=True)
    location_city: Mapped[str] = mapped_column(String(100), nullable=True)
    is_foreign: Mapped[bool] = mapped_column(nullable=False, default=False)

    # --- ML Output (Tier 1) ---
    fraud_score: Mapped[float] = mapped_column(Float, nullable=True)
    fraud_label: Mapped[int] = mapped_column(nullable=True)       # Ground truth: 0=legit, 1=fraud
    decision: Mapped[str] = mapped_column(String(20), nullable=True)  # APPROVE | REVIEW | INVESTIGATE
    model_version: Mapped[str] = mapped_column(String(50), nullable=True)
    feature_version: Mapped[str] = mapped_column(String(20), nullable=True)
    shap_values: Mapped[dict] = mapped_column(JSON, nullable=True)

    # --- Status ---
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING", index=True
    )  # PENDING | APPROVED | REJECTED | UNDER_REVIEW | INVESTIGATING | ESCALATED

    # --- Investigation ---
    investigation_id: Mapped[str] = mapped_column(String(36), nullable=True, index=True)

    # --- Relationships ---
    customer: Mapped["Customer"] = relationship("Customer", back_populates="transactions")  # noqa: F821
    merchant: Mapped["Merchant"] = relationship("Merchant", back_populates="transactions")  # noqa: F821
    disputes: Mapped[list["Dispute"]] = relationship("Dispute", back_populates="transaction")  # noqa: F821

    def __repr__(self) -> str:
        return f"<Transaction id={self.id} amount={self.amount} score={self.fraud_score}>"
