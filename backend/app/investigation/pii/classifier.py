"""investigation/pii/classifier.py — PII data classification."""

def classify_pii(text: str) -> dict:
    """Classifies PII entities found in text."""
    from .detector import detect_pii
    return detect_pii(text)
