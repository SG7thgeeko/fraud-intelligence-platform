"""gateway/routes/audit.py — Audit trail endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.auth.rbac import AnalystUser
from app.platform.database.session import get_db_dependency
from app.shared.models.audit import AuditTrail

router = APIRouter()


@router.get("/", response_model=dict)
async def list_audit_trail(
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
    page: int = 1,
    page_size: int = 50,
    transaction_id: str | None = None,
):
    """List audit trail entries with optional transaction_id filter."""
    query = select(AuditTrail).order_by(AuditTrail.created_at.desc())
    if transaction_id:
        query = query.where(AuditTrail.transaction_id == transaction_id)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    entries = result.scalars().all()

    return {
        "entries": [
            {
                "id": e.id,
                "transaction_id": e.transaction_id,
                "job_id": e.job_id,
                "fraud_score": e.fraud_score,
                "decision": e.decision,
                "analyst_decision": e.analyst_decision,
                "compliance_score": e.compliance_score,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in entries
        ],
        "page": page,
        "page_size": page_size,
    }
