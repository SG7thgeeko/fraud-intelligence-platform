"""shared/models/dispute.py — Customer dispute / complaint ORM model."""
from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Dispute(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "disputes"

    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    complaint_text: Mapped[str] = mapped_column(Text, nullable=False)
    dispute_type: Mapped[str] = mapped_column(String(50), nullable=True)  # FRAUD | DUPLICATE | UNAUTHORISED
    resolution_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="OPEN"
    )  # OPEN | INVESTIGATING | RESOLVED | CLOSED
    resolution_notes: Mapped[str] = mapped_column(Text, nullable=True)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="disputes")  # noqa: F821
    transaction: Mapped["Transaction"] = relationship("Transaction", back_populates="disputes")  # noqa: F821
