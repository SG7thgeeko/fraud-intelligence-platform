"""platform/events/models.py — Event log (every RabbitMQ message persisted)."""
from __future__ import annotations

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class EventLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Lightweight event store — every message published to RabbitMQ is
    also inserted here. Not an event sourcing system; purely an audit
    log for debugging, replay investigation, and compliance reporting.
    """
    __tablename__ = "event_log"

    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    job_id: Mapped[str] = mapped_column(String(36), nullable=True, index=True)
    transaction_id: Mapped[str] = mapped_column(String(36), nullable=True, index=True)
    routing_key: Mapped[str] = mapped_column(String(100), nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    request_id: Mapped[str] = mapped_column(String(36), nullable=True)

    def __repr__(self) -> str:
        return f"<EventLog type={self.event_type} job={self.job_id}>"
