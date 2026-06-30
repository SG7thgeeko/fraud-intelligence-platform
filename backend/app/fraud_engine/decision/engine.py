"""
fraud_engine/decision/engine.py
Decision Engine — routes transactions based on fraud score thresholds.
All thresholds are read from config/risk_policy.yaml.
No hardcoded values.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from app.platform.config.loader import get_settings

logger = logging.getLogger(__name__)

Decision = Literal["APPROVE", "REVIEW", "INVESTIGATE"]


@dataclass
class DecisionResult:
    decision: Decision
    fraud_score: float
    threshold_used: float
    rationale: str
    shap_top_factors: list[str]


class DecisionEngine:
    """
    Routes transactions to the correct workflow tier based on fraud score.

    Score < approve_threshold  → APPROVE  (auto-approved, no investigation)
    Score in review range      → REVIEW   (human review, no AI investigation)
    Score > investigate_threshold → INVESTIGATE (triggers full AI investigation)

    All thresholds are loaded from config/risk_policy.yaml.
    """

    def __init__(self) -> None:
        settings = get_settings()
        t = settings.risk_policy.decision_engine.thresholds
        self.approve_max = t.approve.max
        self.review_min = t.review.min
        self.review_max = t.review.max
        self.investigate_min = t.investigate.min

    def route(
        self,
        fraud_score: float,
        shap_contributions: list[dict] | None = None,
    ) -> DecisionResult:
        """
        Determine the workflow decision for a given fraud score.

        Args:
            fraud_score:       Model output probability (0.0–1.0).
            shap_contributions: Top SHAP features for rationale generation.

        Returns:
            DecisionResult with decision, threshold used, and human-readable rationale.
        """
        top_factors = [c["name"] for c in (shap_contributions or [])[:3]]

        if fraud_score < self.approve_max:
            result = DecisionResult(
                decision="APPROVE",
                fraud_score=fraud_score,
                threshold_used=self.approve_max,
                rationale=f"Fraud score {fraud_score:.4f} is below the approval threshold ({self.approve_max}). Transaction auto-approved.",
                shap_top_factors=top_factors,
            )
        elif fraud_score <= self.review_max:
            factors_str = ", ".join(top_factors) if top_factors else "multiple factors"
            result = DecisionResult(
                decision="REVIEW",
                fraud_score=fraud_score,
                threshold_used=self.review_min,
                rationale=(
                    f"Fraud score {fraud_score:.4f} falls in the human review range "
                    f"({self.review_min}–{self.review_max}). "
                    f"Key risk indicators: {factors_str}. Flagged for analyst review."
                ),
                shap_top_factors=top_factors,
            )
        else:
            factors_str = ", ".join(top_factors) if top_factors else "multiple high-risk factors"
            result = DecisionResult(
                decision="INVESTIGATE",
                fraud_score=fraud_score,
                threshold_used=self.investigate_min,
                rationale=(
                    f"Fraud score {fraud_score:.4f} exceeds the investigation threshold ({self.investigate_min}). "
                    f"High-risk indicators: {factors_str}. AI investigation triggered."
                ),
                shap_top_factors=top_factors,
            )

        logger.info(
            "Decision made",
            extra={
                "decision": result.decision,
                "fraud_score": round(fraud_score, 4),
                "top_factors": top_factors,
            },
        )
        return result


# Module-level singleton
_engine: DecisionEngine | None = None


def get_decision_engine() -> DecisionEngine:
    global _engine
    if _engine is None:
        _engine = DecisionEngine()
    return _engine
