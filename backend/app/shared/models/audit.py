"""shared/models/audit.py — Full data lineage audit trail ORM model."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AuditTrail(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Complete data lineage for every investigation.
    Every step from raw transaction to final analyst decision is recorded here.

    Lineage chain:
        Transaction → Features → Model → Prediction → SHAP
        → Retrieved Docs → Prompt Version → LLM Output
        → Human Decision → Audit
    """
    __tablename__ = "audit_trail"

    transaction_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True, index=True
    )
    job_id: Mapped[str] = mapped_column(String(36), nullable=True, index=True)
    request_id: Mapped[str] = mapped_column(String(36), nullable=True)

    # --- Tier 1: ML Prediction ---
    raw_features: Mapped[dict] = mapped_column(JSON, nullable=True)
    feature_version: Mapped[str] = mapped_column(String(20), nullable=True)
    model_version: Mapped[str] = mapped_column(String(50), nullable=True)
    fraud_score: Mapped[float] = mapped_column(Float, nullable=True)
    decision: Mapped[str] = mapped_column(String(20), nullable=True)
    shap_values: Mapped[dict] = mapped_column(JSON, nullable=True)

    # --- Tier 2: Investigation ---
    retrieved_documents: Mapped[list] = mapped_column(JSON, nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=True)
    masked_context: Mapped[str] = mapped_column(Text, nullable=True)   # Context sent to LLM
    llm_output: Mapped[str] = mapped_column(Text, nullable=True)
    investigation_report: Mapped[str] = mapped_column(Text, nullable=True)
    compliance_score: Mapped[float] = mapped_column(Float, nullable=True)
    compliance_findings: Mapped[str] = mapped_column(Text, nullable=True)

    # --- Human Review ---
    analyst_id: Mapped[str] = mapped_column(String(36), nullable=True)
    analyst_decision: Mapped[str] = mapped_column(String(20), nullable=True)  # APPROVE | REJECT | ESCALATE
    analyst_notes: Mapped[str] = mapped_column(Text, nullable=True)
    review_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    review_completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- Performance Metrics (for evaluation framework) ---
    agent_execution_ms: Mapped[int] = mapped_column(nullable=True)
    retrieval_latency_ms: Mapped[int] = mapped_column(nullable=True)
    queue_wait_ms: Mapped[int] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return f"<AuditTrail tx={self.transaction_id} decision={self.analyst_decision}>"
