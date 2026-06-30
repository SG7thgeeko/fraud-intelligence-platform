"""
investigation/agents/report_generator.py
Report Generator Agent — synthesises all investigation findings into
the final fraud investigation report. Also generates the executive summary.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.investigation.agents.state import InvestigationState
from app.platform.config.loader import get_settings

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parents[5] / "prompts"


async def report_generator_node(state: InvestigationState) -> dict:
    """
    Report generator: synthesises final markdown report and executive summary.
    Uses LLM if available; falls back to structured template.
    """
    settings = get_settings()
    logger.info(
        "Report generator: synthesising final report",
        extra={"transaction_id": state.get("transaction_id")},
    )

    report = ""
    llm_provider_used = state.get("llm_provider", "template")

    # Determine recommended action from narrative if not already set
    narrative = state.get("investigation_narrative", "")
    recommended_action = _extract_recommendation(narrative, state.get("fraud_score", 0.0))

    if settings.llm.provider == "ollama" and state.get("llm_provider") == "ollama":
        try:
            report = await _llm_report(state, settings, recommended_action)
        except Exception as e:
            logger.warning("Ollama report generation failed — using template", extra={"error": str(e)})

    if not report:
        report = _template_report(state, recommended_action)

    executive_summary = _generate_summary(state, recommended_action)
    confidence = _compute_confidence(state)
    report_id = str(uuid.uuid4())

    logger.info(
        "Report generator: complete",
        extra={
            "report_id": report_id,
            "recommended_action": recommended_action,
            "confidence": round(confidence, 2),
        },
    )

    return {
        "report_id": report_id,
        "final_report": report,
        "executive_summary": executive_summary,
        "recommended_action": recommended_action,
        "confidence": confidence,
        "review_required": True,  # Always pause for human review
        "current_stage": "human_review",
        "progress": 90,
    }


def _extract_recommendation(narrative: str, fraud_score: float) -> str:
    """Extract recommended action from narrative text or compute from score."""
    narrative_upper = narrative.upper()
    if "RECOMMENDED ACTION: REJECT" in narrative_upper or "**REJECT**" in narrative_upper:
        return "REJECT"
    elif "RECOMMENDED ACTION: ESCALATE" in narrative_upper or "**ESCALATE**" in narrative_upper:
        return "ESCALATE"
    elif "RECOMMENDED ACTION: APPROVE" in narrative_upper or "**APPROVE**" in narrative_upper:
        return "APPROVE"
    # Score-based fallback
    return "REJECT" if fraud_score >= 0.90 else "ESCALATE"


def _compute_confidence(state: InvestigationState) -> float:
    """Compute overall confidence from model score, compliance score, and evidence."""
    fraud_score = state.get("fraud_score", 0.5)
    compliance_score = state.get("compliance_score", 1.0)
    evidence_count = len(state.get("retrieved_documents", []))
    evidence_bonus = min(evidence_count * 0.02, 0.10)
    return min((fraud_score * 0.6 + compliance_score * 0.3 + evidence_bonus), 0.99)


async def _llm_report(state: InvestigationState, settings, recommended_action: str) -> str:
    """Generate report via Ollama LLM using report.j2 prompt."""
    from langchain_ollama import OllamaLLM

    env = Environment(loader=FileSystemLoader(str(PROMPTS_DIR)))
    template = env.get_template("report.j2")

    transaction_data = state.get("transaction_data", {})
    transaction = {
        "id": state.get("transaction_id"),
        "amount": transaction_data.get("amount", 0),
        "currency": transaction_data.get("currency", "INR"),
        "timestamp": str(transaction_data.get("transaction_timestamp", "")),
        "payment_method": transaction_data.get("payment_method", ""),
        "merchant_id": transaction_data.get("merchant_id", "Unknown"),
        "device_id": transaction_data.get("device_id", "Unknown"),
        "ip_address": "MASKED",
    }

    prompt = template.render(
        transaction=transaction,
        customer_token=state.get("customer_token"),
        fraud_score=state.get("fraud_score"),
        decision=recommended_action,
        compliance_score=state.get("compliance_score", 1.0),
        investigation_narrative=state.get("investigation_narrative", ""),
        compliance_findings=state.get("compliance_findings", ""),
        evidence_list=state.get("retrieved_documents", []),
    )

    llm = OllamaLLM(
        model=settings.llm.ollama.model,
        base_url=settings.llm.ollama.base_url,
        temperature=0.05,  # Very low temperature for structured reports
    )
    return await llm.ainvoke(prompt)


def _template_report(state: InvestigationState, recommended_action: str) -> str:
    """Template-based report generation."""
    t = state.get("transaction_data", {})
    score = state.get("fraud_score", 0.0)
    shap = state.get("shap_contributions", [])
    docs = state.get("retrieved_documents", [])
    confidence = _compute_confidence(state)

    top_features = "\n".join(
        f"{i+1}. **{c['name'].replace('_', ' ').title()}**: {c['value']:.4f} ({c['direction']})"
        for i, c in enumerate(shap[:5])
    )

    evidence_section = "\n".join(
        f"- **{doc.get('source', 'Document')}** (relevance: {doc.get('score', 0):.1%}): {doc.get('snippet', '')[:150]}..."
        for doc in docs[:5]
    ) or "No evidence documents retrieved."

    return f"""# Fraud Investigation Report

## Executive Summary
Transaction `{state.get('transaction_id')}` has been flagged with a fraud score of **{score:.4f}** ({'HIGH RISK' if score > 0.90 else 'MEDIUM RISK'}). The investigation recommends **{recommended_action}** based on ML analysis and {len(docs)} supporting evidence documents.

## Transaction Details
| Field | Value |
|-------|-------|
| Transaction ID | {state.get('transaction_id')} |
| Amount | {t.get('currency', 'INR')} {t.get('amount', 0):,.2f} |
| Timestamp | {t.get('transaction_timestamp', 'N/A')} |
| Payment Method | {t.get('payment_method', 'N/A')} |
| Location | {t.get('location_city', 'N/A')}, {t.get('location_country', 'N/A')} |
| Device | {t.get('device_id', 'N/A')} |
| Customer Token | {state.get('customer_token', 'N/A')} |

## Fraud Risk Assessment
- **ML Fraud Score**: {score:.4f}
- **Risk Level**: {'HIGH' if score > 0.90 else 'MEDIUM'}
- **Decision**: {recommended_action}
- **Confidence**: {confidence:.2f}

## Top Risk Indicators (SHAP)
{top_features or 'No SHAP data available.'}

## Evidence Analysis
{evidence_section}

## Compliance Status
- **PII Compliance**: {'PASS ✅' if state.get('pii_compliant', True) else 'FAIL ❌'}
- **Compliance Score**: {state.get('compliance_score', 1.0):.2f}
- **Findings**: {state.get('compliance_findings', 'No findings.')}

## Investigation Narrative
{state.get('investigation_narrative', 'No narrative generated.')}

## Recommended Action
**{recommended_action}** with confidence {confidence:.2f}.

## Analyst Instructions
1. Review the SHAP feature contributions to understand the primary risk drivers.
2. Check the retrieved evidence documents for corroborating patterns.
3. Verify compliance findings before making a final decision.
4. Select APPROVE, REJECT, or ESCALATE in the investigation workspace.

*Report generated by: Template Engine (Profile: core). For LLM-enhanced reports, run with AI profile.*
"""


def _generate_summary(state: InvestigationState, recommended_action: str) -> str:
    """Generate 3–4 sentence executive summary for dashboard display."""
    score = state.get("fraud_score", 0.0)
    shap = state.get("shap_contributions", [])
    top_factors = [c["name"].replace("_", " ") for c in shap[:2]]
    factors_str = " and ".join(top_factors) if top_factors else "multiple risk factors"

    return (
        f"Transaction {state.get('transaction_id')} received a fraud score of {score:.4f}, "
        f"placing it in the {'high-risk' if score > 0.90 else 'medium-risk'} tier. "
        f"The primary risk drivers are {factors_str}. "
        f"The investigation recommends {recommended_action} with a confidence of {_compute_confidence(state):.0%}."
    )
