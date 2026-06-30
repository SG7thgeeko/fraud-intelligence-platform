"""
fraud_engine/features/engineer.py
Feature engineering pipeline — transforms raw transaction data into
a numerical feature vector ready for ML inference.

Feature version: v1
All computed features are documented inline. The feature schema must
match the training schema — changes require a version bump and retraining.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# Feature version — bump when adding/removing/changing any feature
FEATURE_VERSION = "v1"

# Feature names in the exact order expected by the ML model
FEATURE_NAMES = [
    "amount",                    # Transaction amount (raw INR)
    "amount_log",                # log(amount + 1) — normalises heavy tail
    "hour_of_day",               # 0–23
    "day_of_week",               # 0=Monday, 6=Sunday
    "is_weekend",                # 1 if Saturday/Sunday
    "is_night",                  # 1 if hour < 6 or hour >= 22
    "is_foreign",                # 1 if transaction IP is from a foreign country
    "is_vpn",                    # 1 if device is using VPN
    "is_tor",                    # 1 if device is using Tor
    "is_rooted",                 # 1 if device is rooted/jailbroken
    "device_trust_score",        # 0.0–1.0 device trust score
    "tx_velocity_24h",           # Transaction count from this device in last 24h
    "customer_risk_score",       # 0.0 (LOW) | 0.5 (MEDIUM) | 1.0 (HIGH)
    "previous_fraud_count",      # Number of past fraud cases for this customer
    "merchant_risk_score",       # 0.0 (LOW) | 0.5 (MEDIUM) | 1.0 (HIGH) | 1.5 (CRITICAL)
    "is_merchant_blacklisted",   # 1 if merchant is blacklisted
    "is_ip_blacklisted",         # 1 if source IP is blacklisted
    "payment_method_upi",        # One-hot: UPI
    "payment_method_card",       # One-hot: CARD
    "payment_method_netbanking", # One-hot: NETBANKING
    "payment_method_wallet",     # One-hot: WALLET
]

_RISK_SCORE_MAP = {"LOW": 0.0, "MEDIUM": 0.5, "HIGH": 1.0, "CRITICAL": 1.5}
_PAYMENT_METHODS = ["UPI", "CARD", "NETBANKING", "WALLET"]


def engineer_features(
    transaction: dict,
    customer: dict,
    device: dict | None,
    merchant: dict | None,
    is_ip_blacklisted: bool = False,
) -> dict[str, float]:
    """
    Compute the feature vector for a transaction.

    Args:
        transaction: Raw transaction dict (from DB or API).
        customer:    Customer dict including risk_category and previous_fraud_count.
        device:      Device dict (optional — None if device unknown).
        merchant:    Merchant dict (optional — None if merchant unknown).
        is_ip_blacklisted: Whether the transaction IP is on the blacklist.

    Returns:
        Feature dict keyed by FEATURE_NAMES. All values are float.
    """
    import math

    amount = float(transaction.get("amount", 0.0))

    # --- Temporal features ---
    ts = transaction.get("transaction_timestamp")
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts)
    elif ts is None:
        ts = datetime.now(timezone.utc)

    hour = ts.hour
    dow = ts.weekday()  # 0=Monday, 6=Sunday

    # --- Device features ---
    trust_score = float(device.get("trust_score", 0.8)) if device else 0.5
    is_vpn = int(device.get("is_vpn", False)) if device else 0
    is_tor = int(device.get("is_tor", False)) if device else 0
    is_rooted = int(device.get("is_rooted", False)) if device else 0
    tx_velocity = int(device.get("tx_velocity_24h", 0)) if device else 0

    # --- Customer features ---
    risk_cat = (customer.get("risk_category") or "LOW").upper()
    customer_risk = _RISK_SCORE_MAP.get(risk_cat, 0.0)
    prev_fraud = int(customer.get("previous_fraud_count", 0))

    # --- Merchant features ---
    merchant_risk_tier = (merchant.get("risk_tier") or "LOW").upper() if merchant else "MEDIUM"
    merchant_risk = _RISK_SCORE_MAP.get(merchant_risk_tier, 0.5)
    is_merchant_bl = int(merchant.get("is_blacklisted", False)) if merchant else 0

    # --- Payment method one-hot ---
    pm = (transaction.get("payment_method") or "").upper()
    pm_ohe = {f"payment_method_{m.lower()}": int(pm == m) for m in _PAYMENT_METHODS}

    features = {
        "amount":                    amount,
        "amount_log":                math.log(amount + 1),
        "hour_of_day":               float(hour),
        "day_of_week":               float(dow),
        "is_weekend":                float(dow >= 5),
        "is_night":                  float(hour < 6 or hour >= 22),
        "is_foreign":                float(bool(transaction.get("is_foreign", False))),
        "is_vpn":                    float(is_vpn),
        "is_tor":                    float(is_tor),
        "is_rooted":                 float(is_rooted),
        "device_trust_score":        trust_score,
        "tx_velocity_24h":           float(tx_velocity),
        "customer_risk_score":       customer_risk,
        "previous_fraud_count":      float(prev_fraud),
        "merchant_risk_score":       merchant_risk,
        "is_merchant_blacklisted":   float(is_merchant_bl),
        "is_ip_blacklisted":         float(is_ip_blacklisted),
        **pm_ohe,
    }

    # Validate all expected features are present
    for name in FEATURE_NAMES:
        if name not in features:
            logger.warning("Missing feature — defaulting to 0.0", extra={"feature": name})
            features[name] = 0.0

    return {name: features[name] for name in FEATURE_NAMES}


def feature_vector_to_list(feature_dict: dict[str, float]) -> list[float]:
    """Convert feature dict to ordered list for model input."""
    return [feature_dict[name] for name in FEATURE_NAMES]
