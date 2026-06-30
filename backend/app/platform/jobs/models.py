"""platform/jobs/models.py — Lightweight job management table."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Job(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Tracks the lifecycle of async investigation jobs.
    The Angular frontend polls job status via WebSocket events.
    """
    __tablename__ = "jobs"

    job_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # FRAUD_SCORE | INVESTIGATION | BATCH_SCORE | DOCUMENT_INGEST

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="QUEUED", index=True
    )
    # QUEUED | RUNNING | WAITING_REVIEW | COMPLETED | FAILED | CANCELLED

    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # 0–100 percentage

    current_stage: Mapped[str] = mapped_column(String(100), nullable=True)
    # Human-readable current step: "Retrieving evidence from knowledge base..."

    transaction_id: Mapped[str] = mapped_column(String(36), nullable=True, index=True)
    request_id: Mapped[str] = mapped_column(String(36), nullable=True)

    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    result: Mapped[dict] = mapped_column(JSON, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<Job id={self.id} type={self.job_type} status={self.status} progress={self.progress}%>"
