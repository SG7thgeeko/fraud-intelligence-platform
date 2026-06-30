"""
investigation/agents/state.py
LangGraph investigation workflow state definition.
The state is a TypedDict — every agent node reads from and writes to this state.
"""
from __future__ import annotations

from typing import Any, Literal, TypedDict

Decision = Literal["APPROVE", "REJECT", "ESCALATE", "PENDING"]
AgentStage = Literal[
    "supervisor",
    "retrieval_agent",
    "compliance_agent",
    "investigator",
    "report_generator",
    "human_review",
    "completed",
    "failed",
]


class InvestigationState(TypedDict, total=False):
    """
    Shared state for the LangGraph fraud investigation workflow.

    All agent nodes receive this state as input and return a partial dict
    with the fields they modify. LangGraph merges the partial update
    into the full state automatically.
    """

    # --- Input (set before graph starts) ---
    job_id: str
    transaction_id: str
    customer_id: str
    customer_token: str           # Anonymised token for LLM context (e.g., "CUSTOMER_001")
    fraud_score: float
    shap_values: dict[str, float]  # Feature name → SHAP value
    shap_contributions: list[dict]  # Sorted list of {name, value, direction}
    transaction_data: dict[str, Any]

    # --- Retrieval Agent ---
    retrieved_documents: list[dict]   # [{source, snippet, score, document_type}]
    retrieval_latency_ms: int

    # --- PII Processing ---
    raw_context: str              # Context before masking (never logged)
    masked_context: str           # Context after masking (safe for LLM)
    pii_detections: list[dict]    # Serialised PIIDetection objects
    pii_compliant: bool           # False = RESTRICTED PII found after masking

    # --- Compliance Agent ---
    compliance_score: float       # 0.0–1.0
    compliance_findings: str
    policy_excerpts: list[dict]   # Retrieved policy documents

    # --- Investigator ---
    investigation_narrative: str  # LLM-generated investigation narrative
    similar_cases: list[dict]

    # --- Report Generator ---
    report_id: str
    final_report: str             # Full markdown fraud investigation report
    executive_summary: str        # 3–4 sentence summary for dashboard
    recommended_action: str       # APPROVE | REJECT | ESCALATE
    confidence: float             # 0.0–1.0

    # --- Human Review (HITL) ---
    analyst_id: str
    analyst_decision: str         # APPROVE | REJECT | ESCALATE
    analyst_notes: str
    review_required: bool

    # --- Workflow Control ---
    current_stage: AgentStage
    progress: int                 # 0–100 percentage
    error: str                    # Set if any agent fails
    agent_execution_ms: int       # Total agent execution time

    # --- Metadata ---
    request_id: str
    model_version: str
    feature_version: str
    llm_provider: str             # ollama | template (fallback)
    prompt_version: str           # Version of prompt template used
