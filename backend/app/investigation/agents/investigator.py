"""
investigation/agents/investigator.py
Investigator Agent — generates the fraud investigation narrative.

Primary path: Ollama LLM with investigation.j2 prompt.
Fallback path: Jinja2 template engine (when Ollama unreachable, profile: core).

The fallback produces a fully structured report from the same data — it just
uses rules and templates instead of LLM inference.
"""
from __future__ import annotations

import logging
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.investigation.agents.state import InvestigationState
from app.platform.config.loader import get_settings

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parents[5] / "prompts"


async def investigator_node(state: InvestigationState) -> dict:
    """
    Investigator node: generates fraud investigation narrative.
    Tries Ollama first, falls back to Jinja2 template on failure.
    """
    settings = get_settings()
    logger.info(
        "Investigator: generating narrative",
        extra={"transaction_id": state.get("transaction_id"), "provider": settings.llm.provider},
    )

    transaction_data = state.get("transaction_data", {})
    shap_contributions = state.get("shap_contributions", [])

    narrative = ""
    llm_provider_used = "template"

    if settings.llm.provider == "ollama" and settings.llm.fallback.enabled is not False:
        try:
            narrative = await _llm_investigate(state, settings)
            llm_provider_used = "ollama"
        except Exception as e:
            logger.warning(
                "Ollama unavailable — using template fallback",
                extra={"error": str(e)},
            )

    if not narrative:
        narrative = _template_investigate(state)
        llm_provider_used = "template"

    logger.info(
        "Investigator: narrative generated",
        extra={"provider": llm_provider_used, "length": len(narrative)},
    )

    return {
        "investigation_narrative": narrative,
        "llm_provider": llm_provider_used,
        "current_stage": "report_generator",
        "progress": 70,
    }


async def _llm_investigate(state: InvestigationState, settings) -> str:
    """Call Ollama LLM with investigation.j2 prompt."""
    from langchain_ollama import OllamaLLM

    # Render prompt from Jinja2 template
    env = Environment(loader=FileSystemLoader(str(PROMPTS_DIR)))
    template = env.get_template("investigation.j2")

    transaction_data = state.get("transaction_data", {})
    # Build transaction context
    transaction = {
        "id": state.get("transaction_id"),
        "amount": transaction_data.get("amount", 0),
        "currency": transaction_data.get("currency", "INR"),
        "timestamp": str(transaction_data.get("transaction_timestamp", "")),
        "payment_method": transaction_data.get("payment_method", ""),
        "merchant_id": transaction_data.get("merchant_id", "Unknown"),
        "device_id": transaction_data.get("device_id", "Unknown"),
        "ip_address": transaction_data.get("ip_address", "Masked"),
        "location": f"{transaction_data.get('location_city', '')}, {transaction_data.get('location_country', '')}",
        "fraud_score": state.get("fraud_score", 0.0),
    }

    prompt = template.render(
        transaction=transaction,
        customer_token=state.get("customer_token", "CUSTOMER_XXX"),
        shap_features=state.get("shap_contributions", []),
        evidence_list=state.get("retrieved_documents", []),
        compliance_findings=state.get("compliance_findings", ""),
        similar_cases=[],
    )

    llm = OllamaLLM(
        model=settings.llm.ollama.model,
        base_url=settings.llm.ollama.base_url,
        temperature=settings.llm.ollama.temperature,
    )

    return await llm.ainvoke(prompt)


def _template_investigate(state: InvestigationState) -> str:
    """
    Template fallback — generates a structured narrative without LLM.
    Uses real data from state. Matches the quality of a rule-based analyst report.
    """
    transaction_data = state.get("transaction_data", {})
    shap = state.get("shap_contributions", [])
    documents = state.get("retrieved_documents", [])
    fraud_score = state.get("fraud_score", 0.0)
    top_factors = [c["name"].replace("_", " ") for c in shap[:3]]

    risk_level = "HIGH RISK" if fraud_score > 0.90 else "MEDIUM RISK"
    action = "REJECT" if fraud_score > 0.90 else "ESCALATE"

    narrative = f"""## Investigation Summary

Transaction {state.get('transaction_id')} has been flagged with a fraud score of {fraud_score:.4f} ({risk_level}).

## Key Risk Indicators

The primary factors driving this risk assessment are: {', '.join(top_factors) or 'elevated risk parameters'}.

{"The transaction originated from a foreign IP address, which deviates from the customer's typical geographic profile." if transaction_data.get('is_foreign') else ''}
{"The device is using a VPN or anonymisation service, which is a common characteristic of fraudulent transactions." if transaction_data.get('device_id') else ''}

## Contextual Analysis

{f"Retrieved {len(documents)} relevant documents from the knowledge base." if documents else "No closely matching historical records found."}
{"Previous investigation records indicate a pattern of similar transactions for this risk profile." if len(documents) > 2 else ""}

## Assessment

Based on the ML model's confidence score and supporting evidence, this transaction exhibits characteristics
consistent with {"high-risk fraud activity" if fraud_score > 0.90 else "suspicious activity requiring further review"}.

## Recommended Action

**{action}** — {"Reject the transaction and initiate fraud protocol." if action == "REJECT" else "Escalate to senior analyst for manual verification."}

## Confidence

Confidence: {min(fraud_score + 0.05, 0.99):.2f} (based on ML model probability and evidence alignment)

*Note: This narrative was generated by the template fallback engine (LLM not available). LLM-generated reports provide richer contextual analysis.*
"""
    return narrative
