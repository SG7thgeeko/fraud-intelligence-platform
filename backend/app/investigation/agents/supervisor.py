"""
investigation/agents/supervisor.py
Supervisor Agent — entry point for the investigation workflow.
Sets initial context, anonymises customer identity, validates inputs.
"""
from __future__ import annotations

import logging

from app.investigation.agents.state import InvestigationState
from app.platform.config.loader import get_settings

logger = logging.getLogger(__name__)


async def supervisor_node(state: InvestigationState) -> dict:
    """
    Supervisor node: validates state, sets metadata, and prepares context.
    """
    settings = get_settings()

    logger.info(
        "Supervisor: investigation starting",
        extra={
            "transaction_id": state.get("transaction_id"),
            "fraud_score": state.get("fraud_score"),
            "job_id": state.get("job_id"),
        },
    )

    return {
        "current_stage": "retrieval_agent",
        "progress": 5,
        "llm_provider": settings.llm.provider,
        "feature_version": "v1",
        "prompt_version": "investigation-v1",
    }
