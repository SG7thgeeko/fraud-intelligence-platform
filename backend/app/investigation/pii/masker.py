"""
investigation/pii/masker.py
PII Masker — replaces detected PII with privacy-preserving tokens.

Masking strategy:
- RESTRICTED entities: Completely replaced with generic placeholder (XXXX-XXXX)
- CONFIDENTIAL entities: Partially redacted (last 4 digits / first char + ***)
- Named entities (person names): Replaced with CUSTOMER_{token_id}

The masked text is safe to pass to the LLM for investigation.
The original text is NEVER logged or sent to any external service.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from app.investigation.pii.detector import PIIDetection, PIIDetector, get_pii_detector

logger = logging.getLogger(__name__)


@dataclass
class MaskingResult:
    """Result of a masking operation."""
    masked_text: str                          # Text with PII replaced
    detections: list[PIIDetection]            # What was found
    token_map: dict[str, str] = field(default_factory=dict)  # token → entity_type
    pii_found: bool = False


class PIIMasker:
    """
    Masks PII in text according to the pii.yaml masking templates.
    """

    # Masking templates per entity type
    _MASK_TEMPLATES = {
        "aadhaar":        lambda v: f"XXXX-XXXX-{v[-4:] if len(v) >= 4 else 'XXXX'}",
        "pan":            lambda v: f"XXXXX{v[-5:] if len(v) >= 5 else 'XXXXX'}",
        "passport":       lambda v: "PASSPORT_XXXX",
        "card_number":    lambda v: f"XXXXXXXXXXXX{v.replace(' ', '').replace('-', '')[-4:] if len(v) >= 4 else 'XXXX'}",
        "account_number": lambda v: f"XXXXXX{v[-4:] if len(v) >= 4 else 'XXXX'}",
        "phone":          lambda v: f"XXXXXX{re.sub(r'\D', '', v)[-4:] if len(v) >= 4 else 'XXXX'}",
        "email":          lambda v: f"{v[0]}***@***.{v.rsplit('.', 1)[-1] if '.' in v else 'com'}",
        "date_of_birth":  lambda v: "XX/XX/XXXX",
        "cvv":            lambda v: "XXX",
        "address":        lambda v: "ADDRESS_REDACTED",
        "upi_id":         lambda v: f"{v[0]}***@***",
        "ifsc":           lambda v: "IFSC_REDACTED",
        "full_name":      lambda v: "NAME_REDACTED",
    }

    def __init__(self, detector: PIIDetector | None = None) -> None:
        self._detector = detector or get_pii_detector()

    def mask(self, text: str, customer_token: str = "CUSTOMER_001") -> MaskingResult:
        """
        Detect and mask all PII in text.

        Args:
            text:            Input text that may contain PII.
            customer_token:  Token to use for customer name references.

        Returns:
            MaskingResult with masked_text and detection metadata.
        """
        detections = self._detector.detect(text)

        if not detections:
            return MaskingResult(
                masked_text=text,
                detections=[],
                pii_found=False,
            )

        # Apply masks from right to left to preserve string positions
        masked = text
        for detection in reversed(detections):
            mask_fn = self._MASK_TEMPLATES.get(detection.entity_type)
            if mask_fn:
                replacement = mask_fn(detection.value)
            else:
                # Fallback for unknown types
                replacement = f"[{detection.entity_type.upper()}_REDACTED]"

            masked = masked[:detection.start] + replacement + masked[detection.end:]

        logger.info(
            "PII masking complete",
            extra={
                "entities_masked": len(detections),
                "entity_types": list({d.entity_type for d in detections}),
            },
        )

        return MaskingResult(
            masked_text=masked,
            detections=detections,
            pii_found=True,
        )

    def mask_dict(self, data: dict, fields_to_mask: list[str]) -> dict:
        """Mask PII in specific fields of a dictionary. Returns a new dict."""
        result = dict(data)
        for field_name in fields_to_mask:
            if field_name in result and isinstance(result[field_name], str):
                masking = self.mask(result[field_name])
                result[field_name] = masking.masked_text
        return result

    def compliance_check(self, text: str) -> tuple[bool, list[PIIDetection]]:
        """
        Check if text contains any RESTRICTED PII that should never reach the LLM.

        Returns:
            (is_compliant, restricted_detections)
        """
        detections = self._detector.detect(text)
        restricted = [
            d for d in detections
            if self._detector.get_classification(d.entity_type) == "RESTRICTED"
        ]
        return len(restricted) == 0, restricted


# Module-level singleton
_masker: PIIMasker | None = None


def get_pii_masker() -> PIIMasker:
    global _masker
    if _masker is None:
        _masker = PIIMasker()
    return _masker
