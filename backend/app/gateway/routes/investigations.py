"""gateway/routes/investigations.py — Investigation and human review endpoints."""
from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.auth.rbac import AnalystUser
from app.platform.database.session import get_db_dependency
from app.platform.messaging.bus import get_message_bus
from app.platform.messaging.events import ReviewSubmittedEvent, AuditWriteEvent
from app.shared.models.audit import AuditTrail
from app.shared.models.transaction import Transaction
from app.shared.exceptions import NotFoundError

router = APIRouter()
logger = logging.getLogger(__name__)


class ReviewSubmitRequest(BaseModel):
    decision: str   # APPROVE | REJECT | ESCALATE
    notes: str = ""


@router.get("/{investigation_id}", response_model=dict)
async def get_investigation(
    investigation_id: str,
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
):
    """Get investigation report by investigation ID (maps to audit_trail report_id)."""
    result = await db.execute(
        select(AuditTrail).where(AuditTrail.job_id == investigation_id)
    )
    audit = result.scalar_one_or_none()
    if not audit:
        raise NotFoundError(f"Investigation {investigation_id} not found.")

    return {
        "investigation_id": investigation_id,
        "transaction_id": audit.transaction_id,
        "fraud_score": audit.fraud_score,
        "decision": audit.decision,
        "final_report": audit.investigation_report,
        "compliance_score": audit.compliance_score,
        "compliance_findings": audit.compliance_findings,
        "analyst_decision": audit.analyst_decision,
        "analyst_notes": audit.analyst_notes,
        "shap_values": audit.shap_values,
    }


@router.post("/{investigation_id}/review", response_model=dict)
async def submit_human_review(
    investigation_id: str,
    request: ReviewSubmitRequest,
    background_tasks: BackgroundTasks,
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
):
    """
    Submit analyst decision for a HITL investigation.
    Resumes the LangGraph workflow via review.submitted event.
    """
    if request.decision not in ("APPROVE", "REJECT", "ESCALATE"):
        from app.shared.exceptions import ValidationError
        raise ValidationError("Decision must be APPROVE, REJECT, or ESCALATE.")

    result = await db.execute(
        select(AuditTrail).where(AuditTrail.job_id == investigation_id)
    )
    audit = result.scalar_one_or_none()
    if not audit:
        raise NotFoundError(f"Investigation {investigation_id} not found.")

    # Update audit record with analyst decision
    audit.analyst_id = current_user.id
    audit.analyst_decision = request.decision
    audit.analyst_notes = request.notes

    transaction_id = audit.transaction_id

    # Update transaction status
    if transaction_id:
        tx_result = await db.execute(select(Transaction).where(Transaction.id == transaction_id))
        tx = tx_result.scalar_one_or_none()
        if tx:
            tx.status = (
                "APPROVED" if request.decision == "APPROVE"
                else "REJECTED" if request.decision == "REJECT"
                else "ESCALATED"
            )

    # Publish review.submitted event to resume LangGraph
    bus = get_message_bus()
    review_event = ReviewSubmittedEvent(
        job_id=investigation_id,
        transaction_id=transaction_id or "",
        investigation_id=investigation_id,
        analyst_id=current_user.id,
        analyst_decision=request.decision,
        analyst_notes=request.notes,
    )
    background_tasks.add_task(bus.publish, review_event, routing_key="review.submitted")

    audit_event = AuditWriteEvent(
        job_id=investigation_id,
        transaction_id=transaction_id or "",
        audit_data={
            "action": "HUMAN_REVIEW_SUBMITTED",
            "analyst_id": current_user.id,
            "analyst_decision": request.decision,
        },
    )
    background_tasks.add_task(bus.publish, audit_event, routing_key="audit.write")

    logger.info(
        "Human review submitted",
        extra={
            "investigation_id": investigation_id,
            "decision": request.decision,
            "analyst_id": current_user.id,
        },
    )

    return {
        "investigation_id": investigation_id,
        "analyst_decision": request.decision,
        "status": "Review submitted successfully.",
    }


@router.get("/", response_model=dict)
async def list_investigations(
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
    page: int = 1,
    page_size: int = 20,
):
    """List all investigations."""
    result = await db.execute(
        select(AuditTrail)
        .where(AuditTrail.investigation_report.isnot(None))
        .order_by(AuditTrail.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    audits = result.scalars().all()

    return {
        "investigations": [
            {
                "job_id": a.job_id,
                "transaction_id": a.transaction_id,
                "fraud_score": a.fraud_score,
                "decision": a.decision,
                "analyst_decision": a.analyst_decision,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in audits
        ],
        "page": page,
        "page_size": page_size,
    }
