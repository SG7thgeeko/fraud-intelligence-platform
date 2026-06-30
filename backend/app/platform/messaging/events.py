"""
platform/messaging/events.py
All event type definitions as dataclasses.
Every RabbitMQ message published in this system is one of these types.
This is the single source of truth for the event schema.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------
@dataclass
class BaseEvent:
    event_type: str
    job_id: str = field(default_factory=_uuid)
    timestamp: str = field(default_factory=_now)
    request_id: str = ""


# ---------------------------------------------------------------------------
# Fraud Engine Events
# ---------------------------------------------------------------------------
@dataclass
class TransactionScoredEvent(BaseEvent):
    """Published by fraud_engine after ML inference completes."""
    event_type: str = "transaction.scored"
    transaction_id: str = ""
    customer_id: str = ""
    fraud_score: float = 0.0
    decision: str = ""          # APPROVE | REVIEW | INVESTIGATE
    shap_values: dict[str, float] = field(default_factory=dict)
    feature_version: str = "v1"
    model_version: str = ""


# ---------------------------------------------------------------------------
# Investigation Events
# ---------------------------------------------------------------------------
@dataclass
class InvestigationTriggeredEvent(BaseEvent):
    """Published by gateway when decision engine routes to INVESTIGATE."""
    event_type: str = "investigation.triggered"
    transaction_id: str = ""
    customer_id: str = ""
    fraud_score: float = 0.0
    shap_values: dict[str, float] = field(default_factory=dict)


@dataclass
class InvestigationProgressEvent(BaseEvent):
    """Published by each LangGraph agent node as it executes."""
    event_type: str = "investigation.progress"
    transaction_id: str = ""
    stage: str = ""             # supervisor | retrieval_agent | compliance_agent | investigator | report_generator
    progress: int = 0           # 0–100 percentage
    message: str = ""


@dataclass
class InvestigationCompletedEvent(BaseEvent):
    """Published when report_generator finishes — triggers HITL pause."""
    event_type: str = "investigation.completed"
    transaction_id: str = ""
    report_id: str = ""
    fraud_score: float = 0.0
    recommended_action: str = ""
    confidence: float = 0.0


# ---------------------------------------------------------------------------
# Human Review Events
# ---------------------------------------------------------------------------
@dataclass
class ReviewRequiredEvent(BaseEvent):
    """Published by LangGraph interrupt_before — alerts analyst via WebSocket."""
    event_type: str = "review.required"
    transaction_id: str = ""
    investigation_id: str = ""
    fraud_score: float = 0.0
    recommended_action: str = ""


@dataclass
class ReviewSubmittedEvent(BaseEvent):
    """Published by gateway after analyst submits decision."""
    event_type: str = "review.submitted"
    transaction_id: str = ""
    investigation_id: str = ""
    analyst_id: str = ""
    analyst_decision: str = ""  # APPROVE | REJECT | ESCALATE
    analyst_notes: str = ""


# ---------------------------------------------------------------------------
# Platform Events
# ---------------------------------------------------------------------------
@dataclass
class NotificationEvent(BaseEvent):
    """Consumed by notification service — broadcast to WebSocket clients."""
    event_type: str = "notification.send"
    target_roles: list[str] = field(default_factory=list)   # Roles to notify
    notification_type: str = ""
    title: str = ""
    message: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditWriteEvent(BaseEvent):
    """Consumed by audit service — INSERT into audit_trail."""
    event_type: str = "audit.write"
    transaction_id: str = ""
    audit_data: dict[str, Any] = field(default_factory=dict)
