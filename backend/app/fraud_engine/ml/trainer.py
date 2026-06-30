"""
fraud_engine/ml/trainer.py
Training pipeline for all ML models: Random Forest, XGBoost, LightGBM.
Reads feature vectors from the feature_store table (or synthetic data fallback).
Registers trained models in the model registry with full metrics.

Usage (via PowerShell script):
    .venv\Scripts\python.exe backend\app\fraud_engine\ml\trainer.py --model all
    .venv\Scripts\python.exe backend\app\fraud_engine\ml\trainer.py --model rf
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# Add project root to sys.path for absolute imports
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from app.fraud_engine.features.engineer import FEATURE_NAMES
from app.fraud_engine.ml.registry import get_registry
from app.platform.logging.config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[5] / "data"


def _load_training_data() -> tuple[pd.DataFrame, pd.Series]:
    """
    Load training data. Priority:
    1. IEEE-CIS dataset (data/raw/ieee_cis/) — if downloaded
    2. PaySim dataset (data/raw/paysim/) — fallback
    3. Synthetic data from data/generated/ — always available
    """
    # Try IEEE-CIS first
    ieee_path = DATA_DIR / "raw" / "ieee_cis" / "train_transaction.csv"
    if ieee_path.exists():
        logger.info("Loading IEEE-CIS dataset", extra={"path": str(ieee_path)})
        df = pd.read_csv(ieee_path)
        return _prepare_ieee_cis(df)

    # Try generated synthetic data
    synthetic_path = DATA_DIR / "generated" / "transactions.csv"
    if synthetic_path.exists():
        logger.info("Loading synthetic transaction data", extra={"path": str(synthetic_path)})
        df = pd.read_csv(synthetic_path)
        return _prepare_synthetic(df)

    # Last resort — generate in-memory synthetic data for initial run
    logger.warning("No training data found — generating minimal in-memory synthetic dataset")
    return _generate_minimal_synthetic()


def _prepare_ieee_cis(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Map IEEE-CIS columns to our FEATURE_NAMES schema."""
    features = pd.DataFrame()
    features["amount"] = df.get("TransactionAmt", pd.Series(dtype=float)).fillna(0.0)
    features["amount_log"] = np.log(features["amount"] + 1)
    features["hour_of_day"] = (df.get("TransactionDT", pd.Series(dtype=float)).fillna(0) % 86400 // 3600).astype(float)
    features["day_of_week"] = ((df.get("TransactionDT", pd.Series(dtype=float)).fillna(0) // 86400) % 7).astype(float)
    features["is_weekend"] = (features["day_of_week"] >= 5).astype(float)
    features["is_night"] = ((features["hour_of_day"] < 6) | (features["hour_of_day"] >= 22)).astype(float)
    features["is_foreign"] = df.get("addr2", pd.Series(dtype=float)).notna().astype(float)
    features["is_vpn"] = 0.0
    features["is_tor"] = 0.0
    features["is_rooted"] = 0.0
    features["device_trust_score"] = 0.8
    features["tx_velocity_24h"] = 1.0
    features["customer_risk_score"] = 0.0
    features["previous_fraud_count"] = 0.0
    features["merchant_risk_score"] = 0.0
    features["is_merchant_blacklisted"] = 0.0
    features["is_ip_blacklisted"] = 0.0
    card4 = df.get("card4", pd.Series(dtype=str)).fillna("")
    features["payment_method_card"] = 1.0
    features["payment_method_upi"] = 0.0
    features["payment_method_netbanking"] = 0.0
    features["payment_method_wallet"] = 0.0
    features = features.fillna(0.0)
    labels = df.get("isFraud", pd.Series(dtype=int)).fillna(0).astype(int)
    return features[FEATURE_NAMES], labels


def _prepare_synthetic(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Prepare synthetic data that already matches FEATURE_NAMES schema."""
    available = [col for col in FEATURE_NAMES if col in df.columns]
    missing = [col for col in FEATURE_NAMES if col not in df.columns]
    for col in missing:
        df[col] = 0.0
    labels = df.get("fraud_label", pd.Series(0, index=df.index)).astype(int)
    return df[FEATURE_NAMES], labels


def _generate_minimal_synthetic(n_samples: int = 10000) -> tuple[pd.DataFrame, pd.Series]:
    """
    Generate a minimal synthetic dataset for the very first run before
    real datasets are downloaded. Class imbalance mirrors real fraud (~2%).
    """
    rng = np.random.default_rng(42)
    n_fraud = int(n_samples * 0.02)
    n_legit = n_samples - n_fraud

    def _legit_row():
        return {
            "amount": rng.lognormal(7, 1),
            "amount_log": 0,
            "hour_of_day": rng.integers(8, 20),
            "day_of_week": rng.integers(0, 5),
            "is_weekend": 0.0,
            "is_night": 0.0,
            "is_foreign": 0.0,
            "is_vpn": 0.0, "is_tor": 0.0, "is_rooted": 0.0,
            "device_trust_score": rng.uniform(0.7, 1.0),
            "tx_velocity_24h": rng.integers(1, 3),
            "customer_risk_score": 0.0,
            "previous_fraud_count": 0.0,
            "merchant_risk_score": 0.0,
            "is_merchant_blacklisted": 0.0,
            "is_ip_blacklisted": 0.0,
            "payment_method_upi": 1.0,
            "payment_method_card": 0.0,
            "payment_method_netbanking": 0.0,
            "payment_method_wallet": 0.0,
        }

    def _fraud_row():
        row = _legit_row()
        row.update({
            "amount": rng.lognormal(11, 1),  # Large amounts
            "is_foreign": float(rng.random() > 0.3),
            "is_vpn": float(rng.random() > 0.5),
            "device_trust_score": rng.uniform(0.0, 0.4),
            "tx_velocity_24h": float(rng.integers(5, 15)),
            "customer_risk_score": rng.choice([0.5, 1.0]),
            "previous_fraud_count": float(rng.integers(1, 5)),
            "is_ip_blacklisted": float(rng.random() > 0.4),
        })
        return row

    rows = [_legit_row() for _ in range(n_legit)] + [_fraud_row() for _ in range(n_fraud)]
    df = pd.DataFrame(rows)
    df["amount_log"] = np.log(df["amount"] + 1)
    labels = pd.Series([0] * n_legit + [1] * n_fraud)
    return df[FEATURE_NAMES], labels


def _compute_metrics(y_true, y_pred, y_prob) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
    }


def train_random_forest(X_train, X_test, y_train, y_test) -> tuple:
    logger.info("Training Random Forest v1...")
    t0 = time.time()
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    duration = time.time() - t0
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    metrics = _compute_metrics(y_test, y_pred, y_prob)
    logger.info("RF training complete", extra={"duration_s": round(duration, 1), "metrics": metrics})
    return model, metrics, {"n_estimators": 200, "max_depth": 15, "min_samples_split": 5, "class_weight": "balanced"}


def train_xgboost(X_train, X_test, y_train, y_test) -> tuple:
    from xgboost import XGBClassifier
    logger.info("Training XGBoost v2...")
    t0 = time.time()
    scale = int((y_train == 0).sum() / max((y_train == 1).sum(), 1))
    model = XGBClassifier(
        n_estimators=300, max_depth=8, learning_rate=0.05,
        scale_pos_weight=scale, random_state=42, n_jobs=-1,
        eval_metric="logloss", verbosity=0,
    )
    model.fit(X_train, y_train)
    duration = time.time() - t0
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    metrics = _compute_metrics(y_test, y_pred, y_prob)
    logger.info("XGBoost training complete", extra={"duration_s": round(duration, 1), "metrics": metrics})
    return model, metrics, {"n_estimators": 300, "max_depth": 8, "learning_rate": 0.05, "scale_pos_weight": scale}


def train_lightgbm(X_train, X_test, y_train, y_test) -> tuple:
    from lightgbm import LGBMClassifier
    logger.info("Training LightGBM v3...")
    t0 = time.time()
    model = LGBMClassifier(
        n_estimators=500, num_leaves=63, learning_rate=0.05,
        class_weight="balanced", random_state=42, n_jobs=-1, verbosity=-1,
    )
    model.fit(X_train, y_train)
    duration = time.time() - t0
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    metrics = _compute_metrics(y_test, y_pred, y_prob)
    logger.info("LightGBM training complete", extra={"duration_s": round(duration, 1), "metrics": metrics})
    return model, metrics, {"n_estimators": 500, "num_leaves": 63, "learning_rate": 0.05}


def main(model_arg: str = "all") -> None:
    logger.info("Loading training data...")
    X, y = _load_training_data()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    logger.info(
        "Dataset split",
        extra={"train": len(X_train), "test": len(X_test), "fraud_rate": f"{y.mean():.2%}"},
    )

    registry = get_registry()
    trained_models = []

    if model_arg in ("all", "rf"):
        model, metrics, params = train_random_forest(X_train, X_test, y_train, y_test)
        registry.register("fraud_rf_v1", "RandomForestClassifier", model, metrics, params, "ieee_cis_or_synthetic")
        trained_models.append(("fraud_rf_v1", metrics))

    if model_arg in ("all", "xgb"):
        model, metrics, params = train_xgboost(X_train, X_test, y_train, y_test)
        registry.register("fraud_xgb_v2", "XGBClassifier", model, metrics, params, "ieee_cis_or_synthetic")
        trained_models.append(("fraud_xgb_v2", metrics))

    if model_arg in ("all", "lgbm"):
        model, metrics, params = train_lightgbm(X_train, X_test, y_train, y_test)
        registry.register("fraud_lgbm_v3", "LGBMClassifier", model, metrics, params, "ieee_cis_or_synthetic")
        trained_models.append(("fraud_lgbm_v3", metrics))

    # Promote the model with the best ROC-AUC as active
    if trained_models:
        best_id = max(trained_models, key=lambda x: x[1].get("roc_auc", 0))[0]
        registry.promote(best_id)
        logger.info("Best model promoted", extra={"model_id": best_id})

    print("\n✅ Training complete. Results:")
    for model_id, metrics in trained_models:
        print(f"   {model_id}: ROC-AUC={metrics['roc_auc']:.4f} F1={metrics['f1_score']:.4f}")
    print(f"   Active model: {registry.get_active_model_id()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train fraud detection ML models")
    parser.add_argument("--model", default="all", choices=["all", "rf", "xgb", "lgbm"])
    args = parser.parse_args()
    main(args.model)
