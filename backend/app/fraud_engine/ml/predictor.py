"""
fraud_engine/ml/predictor.py
Real-time fraud prediction — loads the active model from the registry
and runs inference on a single feature vector.
"""
from __future__ import annotations

import logging
from typing import Any

import numpy as np

from app.fraud_engine.features.engineer import FEATURE_NAMES, feature_vector_to_list
from app.fraud_engine.ml.registry import get_registry

logger = logging.getLogger(__name__)


class FraudPredictor:
    """
    Loads the active model from the registry and performs single-record inference.
    The model is lazily loaded on first prediction and cached in memory.
    """

    def __init__(self) -> None:
        self._registry = get_registry()

    def predict(self, feature_dict: dict[str, float]) -> dict[str, Any]:
        """
        Run inference on a feature vector.

        Returns:
            {
                "fraud_score": float,          # Probability of fraud (0.0–1.0)
                "fraud_label": int,            # Binary prediction (0 or 1)
                "model_version": str,
                "feature_version": str,
            }
        """
        model = self._registry.load_active_model()
        meta = self._registry.get_active_metadata() or {}

        # Convert dict to ordered numpy array
        feature_vector = np.array(feature_vector_to_list(feature_dict)).reshape(1, -1)

        # Predict probability
        proba = model.predict_proba(feature_vector)[0]
        fraud_score = float(proba[1])  # Probability of class 1 (fraud)
        fraud_label = int(fraud_score >= 0.5)

        logger.debug(
            "Inference complete",
            extra={
                "fraud_score": round(fraud_score, 4),
                "model_version": meta.get("id", "unknown"),
            },
        )

        return {
            "fraud_score": fraud_score,
            "fraud_label": fraud_label,
            "model_version": meta.get("id", "unknown"),
            "feature_version": meta.get("feature_version", "v1"),
        }

    def batch_predict(self, feature_dicts: list[dict[str, float]]) -> list[dict[str, Any]]:
        """Run inference on a batch of feature vectors."""
        return [self.predict(fd) for fd in feature_dicts]


# Module-level singleton
_predictor: FraudPredictor | None = None


def get_predictor() -> FraudPredictor:
    global _predictor
    if _predictor is None:
        _predictor = FraudPredictor()
    return _predictor
