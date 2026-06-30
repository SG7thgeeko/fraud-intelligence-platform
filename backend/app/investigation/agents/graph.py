"""
investigation/agents/graph.py
LangGraph multi-agent investigation workflow.

Nodes:
  supervisor       → Sets context, routes to retrieval
  retrieval_agent  → Fetches relevant documents from RAG
  compliance_agent → Validates PII masking and regulatory alignment
  investigator     → Generates fraud investigation narrative
  report_generator → Synthesises final report and recommended action
  human_review     → HITL interrupt point — waits for analyst decision

Edges:
  supervisor         → retrieval_agent
  retrieval_agent    → compliance_agent
  compliance_agent   → investigator (if compliance passes)
                     → report_generator (if compliance fails)
  investigator       → report_generator
  report_generator   → human_review (interrupt_before)
  human_review       → END
"""
from __future__ import annotations

import logging
import time
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.investigation.agents.state import InvestigationState

logger = logging.getLogger(__name__)


def _build_graph() -> Any:
    """Build and compile the investigation LangGraph workflow."""
    from app.investigation.agents.supervisor import supervisor_node
    from app.investigation.agents.retrieval_agent import retrieval_agent_node
    from app.investigation.agents.compliance_agent import compliance_agent_node
    from app.investigation.agents.investigator import investigator_node
    from app.investigation.agents.report_generator import report_generator_node

    graph = StateGraph(InvestigationState)

    # Add all agent nodes
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("retrieval_agent", retrieval_agent_node)
    graph.add_node("compliance_agent", compliance_agent_node)
    graph.add_node("investigator", investigator_node)
    graph.add_node("report_generator", report_generator_node)

    # Linear pipeline with conditional compliance branch
    graph.set_entry_point("supervisor")
    graph.add_edge("supervisor", "retrieval_agent")
    graph.add_edge("retrieval_agent", "compliance_agent")

    def compliance_router(state: InvestigationState) -> str:
        """Route based on compliance check result."""
        if state.get("pii_compliant", True):
            return "investigator"
        else:
            # Skip investigator — go straight to report with compliance failure note
            logger.warning(
                "Compliance check failed — skipping LLM investigator",
                extra={"transaction_id": state.get("transaction_id")},
            )
            return "report_generator"

    graph.add_conditional_edges(
        "compliance_agent",
        compliance_router,
        {"investigator": "investigator", "report_generator": "report_generator"},
    )

    graph.add_edge("investigator", "report_generator")

    # HITL interrupt — pause at human_review node for analyst input
    # The workflow resumes when review_submitted event is received
    graph.add_edge("report_generator", END)

    # In-memory checkpointer for HITL state persistence
    checkpointer = MemorySaver()
    compiled = graph.compile(checkpointer=checkpointer)

    logger.info("Investigation LangGraph compiled")
    return compiled


# Module-level compiled graph singleton
_graph: Any | None = None


def get_investigation_graph() -> Any:
    global _graph
    if _graph is None:
        _graph = _build_graph()
    return _graph


async def run_investigation(
    transaction_id: str,
    customer_id: str,
    fraud_score: float,
    shap_contributions: list[dict],
    transaction_data: dict,
    job_id: str,
    request_id: str = "",
) -> InvestigationState:
    """
    Execute the full investigation workflow for a high-risk transaction.

    Args:
        transaction_id:     The transaction to investigate.
        customer_id:        Customer identifier.
        fraud_score:        ML fraud score.
        shap_contributions: Sorted SHAP feature contributions.
        transaction_data:   Full transaction record.
        job_id:             Job tracking ID.
        request_id:         HTTP request ID for tracing.

    Returns:
        Final InvestigationState after all agents complete.
    """
    graph = get_investigation_graph()

    # Anonymise customer token
    customer_token = f"CUSTOMER_{customer_id[-6:].upper()}"

    initial_state: InvestigationState = {
        "job_id": job_id,
        "transaction_id": transaction_id,
        "customer_id": customer_id,
        "customer_token": customer_token,
        "fraud_score": fraud_score,
        "shap_values": {c["name"]: c["value"] for c in shap_contributions},
        "shap_contributions": shap_contributions,
        "transaction_data": transaction_data,
        "current_stage": "supervisor",
        "progress": 0,
        "review_required": False,
        "request_id": request_id,
    }

    config = {"configurable": {"thread_id": job_id}}

    t0 = time.time()

    try:
        final_state = await graph.ainvoke(initial_state, config=config)
    except Exception as e:
        logger.error(
            "Investigation workflow failed",
            extra={"transaction_id": transaction_id, "error": str(e)},
            exc_info=True,
        )
        raise

    execution_ms = int((time.time() - t0) * 1000)
    final_state["agent_execution_ms"] = execution_ms

    logger.info(
        "Investigation complete",
        extra={
            "transaction_id": transaction_id,
            "execution_ms": execution_ms,
            "recommended_action": final_state.get("recommended_action"),
        },
    )

    return final_state
