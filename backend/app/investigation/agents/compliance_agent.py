"""
investigation/agents/compliance_agent.py
Compliance Agent — validates that the investigation context contains no
unmasked RESTRICTED PII before it is sent to the LLM.

If PII compliance passes: state.pii_compliant = True
If RESTRICTED PII is detected after masking: state.pii_compliant = False
  → The investigator node is skipped.
  → The report is generated with a compliance failure notice.
"""
from __future__ import annotations

import logging
from typing import Any

from app.investigation.agents.state import InvestigationState
from app.investigation.pii.masker import get_pii_masker

logger = logging.getLogger(__name__)


async def compliance_agent_node(state: InvestigationState) -> dict:
    """
    Compliance agent:
    1. Builds raw context from transaction data and retrieved documents.
    2. Applies PII masking.
    3. Checks for any remaining RESTRICTED PII.
    4. Sets compliance score.
    """
    transaction_data = state.get("transaction_data", {})
    documents = state.get("retrieved_documents", [])
    customer_token = state.get("customer_token", "CUSTOMER_XXX")
    fraud_score = state.get("fraud_score", 0.0)

    logger.info(
        "Compliance agent: validating PII masking",
        extra={"transaction_id": state.get("transaction_id")},
    )

    # Build raw context string from all available data
    raw_context_parts = [
        f"Transaction ID: {state.get('transaction_id')}",
        f"Amount: {transaction_data.get('currency', 'INR')} {transaction_data.get('amount', 0)}",
        f"Customer ID: {state.get('customer_id')}",
        f"Merchant: {transaction_data.get('merchant_id', 'Unknown')}",
        f"Device: {transaction_data.get('device_id', 'Unknown')}",
        f"IP: {transaction_data.get('ip_address', 'Unknown')}",
        f"Location: {transaction_data.get('location_city', '')}, {transaction_data.get('location_country', '')}",
        "",
        "Evidence:",
    ]

    for doc in documents:
        raw_context_parts.append(f"- [{doc.get('source', 'Unknown')}]: {doc.get('snippet', '')}")

    raw_context = "\n".join(raw_context_parts)

    # Apply PII masking
    masker = get_pii_masker()
    masking_result = masker.mask(raw_context, customer_token=customer_token)
    masked_context = masking_result.masked_text

    # Compliance check — verify no RESTRICTED PII remains after masking
    is_compliant, restricted_detections = masker.compliance_check(masked_context)

    if not is_compliant:
        logger.warning(
            "RESTRICTED PII detected in masked context",
            extra={
                "entity_types": [d.entity_type for d in restricted_detections],
                "transaction_id": state.get("transaction_id"),
            },
        )
        compliance_findings = (
            f"⚠️ COMPLIANCE FAILURE: {len(restricted_detections)} RESTRICTED PII entities "
            f"({', '.join(d.entity_type for d in restricted_detections)}) "
            "were detected in the masked context. LLM investigation skipped. "
            "Manual compliance review required."
        )
        compliance_score = 0.0
    else:
        compliance_findings = (
            "✅ PII compliance check passed. No RESTRICTED PII detected in masked context. "
            "Context is safe for LLM investigation."
        )
        # Partial compliance if CONFIDENTIAL data was masked (expected/acceptable)
        if masking_result.pii_found:
            compliance_score = 0.90
            compliance_findings += f" {len(masking_result.detections)} CONFIDENTIAL/INTERNAL entities masked."
        else:
            compliance_score = 1.0

    pii_detections_serialised = [
        {
            "entity_type": d.entity_type,
            "sensitivity": d.sensitivity,
            "start": d.start,
            "end": d.end,
            # NOTE: value is intentionally NOT included — never log original PII
        }
        for d in masking_result.detections
    ]

    logger.info(
        "Compliance agent: complete",
        extra={
            "compliant": is_compliant,
            "compliance_score": compliance_score,
            "entities_masked": len(masking_result.detections),
        },
    )

    return {
        "masked_context": masked_context,
        "pii_compliant": is_compliant,
        "pii_detections": pii_detections_serialised,
        "compliance_score": compliance_score,
        "compliance_findings": compliance_findings,
        "current_stage": "investigator" if is_compliant else "report_generator",
        "progress": 50,
    }
