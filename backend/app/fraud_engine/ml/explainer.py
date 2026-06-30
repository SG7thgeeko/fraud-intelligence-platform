"""
fraud_engine/ml/explainer.py
SHAP-based feature importance for ML predictions.
Uses shap.TreeExplainer for tree-based models.
Falls back to sklearn permutation importance if SHAP is unavailable
(e.g., compilation issues on some Windows configurations).
"""
from __future__ import annotations

import logging
from typing import Any

import numpy as np

from app.fraud_engine.features.engineer import FEATURE_NAMES, feature_vector_to_list

logger = logging.getLogger(__name__)


def explain_prediction(
    model: Any,
    feature_dict: dict[str, float],
    top_k: int = 10,
) -> list[dict[str, Any]]:
    """
    Compute feature importance for a single prediction.

    Returns a list of {name, value, direction} dicts sorted by |value|.
    Positive values increase fraud risk; negative values reduce it.

    Args:
        model:        Trained sklearn/XGBoost/LightGBM model.
        feature_dict: Feature vector as dict keyed by FEATURE_NAMES.
        top_k:        Number of top features to return.

    Returns:
        List of feature contribution dicts, sorted by absolute SHAP value.
    """
    feature_vector = np.array(feature_vector_to_list(feature_dict)).reshape(1, -1)

    try:
        return _shap_explain(model, feature_vector, top_k)
    except Exception as e:
        logger.warning(
            "SHAP failed — falling back to tree feature importance",
            extra={"error": str(e)},
        )
        return _fallback_explain(model, feature_dict, top_k)


def _shap_explain(model: Any, feature_vector: np.ndarray, top_k: int) -> list[dict]:
    """SHAP TreeExplainer — primary path for tree-based models."""
    import shap

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(feature_vector)

    # For classifiers, shap_values is a list [class_0_values, class_1_values]
    # We want class 1 (fraud) SHAP values
    if isinstance(shap_values, list):
        values = shap_values[1][0]
    else:
        values = shap_values[0]

    contributions = [
        {
            "name": FEATURE_NAMES[i],
            "value": float(values[i]),
            "feature_value": float(feature_vector[0][i]),
            "direction": "increases_risk" if values[i] > 0 else "reduces_risk",
        }
        for i in range(len(FEATURE_NAMES))
    ]

    # Sort by absolute SHAP value (most influential first)
    contributions.sort(key=lambda x: abs(x["value"]), reverse=True)
    return contributions[:top_k]


def _fallback_explain(
    model: Any,
    feature_dict: dict[str, float],
    top_k: int,
) -> list[dict]:
    """
    Fallback using model's built-in feature_importances_ attribute.
    Less precise than SHAP (global importance, not local attribution)
    but always available for tree-based sklearn/XGBoost/LightGBM models.
    """
    importances: np.ndarray | None = getattr(model, "feature_importances_", None)
    if importances is None:
        # Last resort — return uniform pseudo-importance
        logger.warning("Model has no feature_importances_ — returning uniform attribution")
        importances = np.ones(len(FEATURE_NAMES)) / len(FEATURE_NAMES)

    # Sign the importance using the feature value relative to mean
    # Positive feature values get positive sign; zero/negative get negative
    contributions = [
        {
            "name": FEATURE_NAMES[i],
            "value": float(importances[i]) * (1.0 if feature_dict.get(FEATURE_NAMES[i], 0) > 0 else -0.5),
            "feature_value": float(feature_dict.get(FEATURE_NAMES[i], 0.0)),
            "direction": "increases_risk" if feature_dict.get(FEATURE_NAMES[i], 0) > 0 else "reduces_risk",
        }
        for i in range(len(FEATURE_NAMES))
    ]

    contributions.sort(key=lambda x: abs(x["value"]), reverse=True)
    return contributions[:top_k]


def shap_to_dict(shap_contributions: list[dict]) -> dict[str, float]:
    """Convert SHAP contribution list to a flat {feature_name: value} dict."""
    return {c["name"]: c["value"] for c in shap_contributions}
