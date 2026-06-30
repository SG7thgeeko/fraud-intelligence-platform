"""gateway/routes/monitoring.py — System metrics and evaluation endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.auth.rbac import AnalystUser
from app.platform.database.session import get_db_dependency
from app.shared.models.transaction import Transaction
from app.shared.models.audit import AuditTrail
from app.gateway.websocket.handler import manager

router = APIRouter()


@router.get("/stats", response_model=dict)
async def get_system_stats(
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
):
    """Real-time system statistics for the monitoring dashboard."""
    # Transaction volume
    tx_count_result = await db.execute(select(func.count(Transaction.id)))
    total_transactions = tx_count_result.scalar() or 0

    # Decision distribution
    decision_result = await db.execute(
        select(Transaction.decision, func.count(Transaction.id))
        .where(Transaction.decision.isnot(None))
        .group_by(Transaction.decision)
    )
    decision_distribution = {row[0]: row[1] for row in decision_result.all()}

    # Average fraud score
    avg_score_result = await db.execute(
        select(func.avg(Transaction.fraud_score)).where(Transaction.fraud_score.isnot(None))
    )
    avg_fraud_score = float(avg_score_result.scalar() or 0.0)

    # Pending reviews
    review_result = await db.execute(
        select(func.count(Transaction.id)).where(Transaction.status == "UNDER_REVIEW")
    )
    pending_reviews = review_result.scalar() or 0

    # Analyst override rate
    override_result = await db.execute(
        select(func.count(AuditTrail.id)).where(
            AuditTrail.analyst_decision.isnot(None),
            AuditTrail.decision != AuditTrail.analyst_decision,
        )
    )
    override_count = override_result.scalar() or 0
    audit_total_result = await db.execute(
        select(func.count(AuditTrail.id)).where(AuditTrail.analyst_decision.isnot(None))
    )
    audit_total = audit_total_result.scalar() or 1
    override_rate = round(override_count / audit_total, 4)

    return {
        "total_transactions": total_transactions,
        "decision_distribution": decision_distribution,
        "average_fraud_score": round(avg_fraud_score, 4),
        "pending_reviews": pending_reviews,
        "analyst_override_rate": override_rate,
        "websocket_clients": manager.connected_count,
    }


@router.get("/model", response_model=dict)
async def get_model_info():
    """Get active model information from the registry."""
    from app.fraud_engine.ml.registry import get_registry
    registry = get_registry()
    meta = registry.get_active_metadata()
    if not meta:
        return {"error": "No active model. Run scripts/train.ps1 first."}
    return meta
