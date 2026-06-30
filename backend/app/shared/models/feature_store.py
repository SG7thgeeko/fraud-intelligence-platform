"""shared/models/feature_store.py — Lightweight feature store table."""
from __future__ import annotations

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class FeatureStore(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Lightweight feature store — stores engineered feature vectors
    separately from raw transactions. The ML service reads from this
    table rather than re-computing features on every inference call.
    """
    __tablename__ = "feature_store"

    transaction_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False, index=True, unique=True
    )
    feature_vector: Mapped[dict] = mapped_column(JSON, nullable=False)
    feature_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    # feature_version allows tracking which feature engineering schema was used
    # to produce this vector — essential for model-feature compatibility checks

    def __repr__(self) -> str:
        return f"<FeatureStore tx={self.transaction_id} version={self.feature_version}>"
