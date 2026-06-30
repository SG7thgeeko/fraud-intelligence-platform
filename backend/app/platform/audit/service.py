"""
platform/audit/service.py
Audit service — consumes audit.write events and persists them
to the audit_trail table.
"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


async def audit_handler(payload: dict[str, Any]) -> None:
    """
    Handles audit.write events from the message bus.
    Persists audit records to the audit_trail table.
    """
    from app.platform.database.session import get_db
    from app.shared.models.audit import AuditTrail

    transaction_id = payload.get("transaction_id")
    job_id = payload.get("job_id")
    audit_data = payload.get("audit_data", {})

    async with get_db() as db:
        audit = AuditTrail(
            transaction_id=transaction_id,
            job_id=job_id,
            request_id=payload.get("request_id", ""),
            fraud_score=audit_data.get("fraud_score"),
            decision=audit_data.get("decision"),
            model_version=audit_data.get("model_version"),
            shap_values=audit_data.get("shap_values"),
            analyst_id=audit_data.get("analyst_id"),
            analyst_decision=audit_data.get("analyst_decision"),
            analyst_notes=audit_data.get("analyst_notes"),
        )
        db.add(audit)

    logger.info(
        "Audit record written",
        extra={"transaction_id": transaction_id, "action": audit_data.get("action")},
    )
