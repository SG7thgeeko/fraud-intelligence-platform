"""
investigation/pii/detector.py
PII Detection — finds all PII entities in text using regex patterns
loaded from config/pii.yaml.

Returns structured detection results with position, type, and sensitivity.
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass
from typing import Any

from app.platform.config.loader import get_settings

logger = logging.getLogger(__name__)


@dataclass
class PIIDetection:
    """A single PII entity found in text."""
    entity_type: str           # aadhaar | pan | card_number | phone | email | ...
    sensitivity: str           # RESTRICTED | CONFIDENTIAL | INTERNAL | PUBLIC
    value: str                 # Original detected value
    start: int                 # Start position in text
    end: int                   # End position in text


class PIIDetector:
    """
    Detects PII entities in text using regex patterns from config/pii.yaml.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._config = settings  # we load pii.yaml separately
        self._patterns: dict[str, re.Pattern] = {}
        self._classification: dict[str, str] = {}  # entity_type → sensitivity
        self._load_config()

    def _load_config(self) -> None:
        """Load PII patterns and classification from pii.yaml."""
        from pathlib import Path
        import yaml

        pii_path = Path(__file__).resolve().parents[5] / "config" / "pii.yaml"
        if not pii_path.exists():
            logger.warning("pii.yaml not found — PII detection will be limited")
            return

        with open(pii_path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)

        pii = raw.get("pii", {})
        classification = pii.get("classification", {})
        patterns_raw = pii.get("patterns", {})

        # Build reverse lookup: entity_type → sensitivity
        for sensitivity, types in classification.items():
            for entity_type in types:
                self._classification[entity_type] = sensitivity

        # Compile regex patterns
        for entity_type, config in patterns_raw.items():
            if "regex" in config:
                try:
                    self._patterns[entity_type] = re.compile(
                        config["regex"], re.IGNORECASE
                    )
                except re.error as e:
                    logger.error("Invalid PII regex", extra={"entity_type": entity_type, "error": str(e)})

        logger.info(
            "PII detector initialised",
            extra={"patterns": list(self._patterns.keys())},
        )

    def detect(self, text: str) -> list[PIIDetection]:
        """
        Find all PII entities in text.

        Returns:
            List of PIIDetection objects, sorted by start position.
        """
        detections: list[PIIDetection] = []

        for entity_type, pattern in self._patterns.items():
            for match in pattern.finditer(text):
                sensitivity = self._classification.get(entity_type, "CONFIDENTIAL")
                detections.append(
                    PIIDetection(
                        entity_type=entity_type,
                        sensitivity=sensitivity,
                        value=match.group(),
                        start=match.start(),
                        end=match.end(),
                    )
                )

        # Sort by start position for consistent masking
        detections.sort(key=lambda d: d.start)

        if detections:
            logger.info(
                "PII detected",
                extra={
                    "entity_types": [d.entity_type for d in detections],
                    "count": len(detections),
                },
            )

        return detections

    def has_pii(self, text: str) -> bool:
        """Quick check — returns True if any PII is found in text."""
        return bool(self.detect(text))

    def get_classification(self, entity_type: str) -> str:
        """Get sensitivity classification for an entity type."""
        return self._classification.get(entity_type, "CONFIDENTIAL")


# Module-level singleton
_detector: PIIDetector | None = None


def get_pii_detector() -> PIIDetector:
    global _detector
    if _detector is None:
        _detector = PIIDetector()
    return _detector
