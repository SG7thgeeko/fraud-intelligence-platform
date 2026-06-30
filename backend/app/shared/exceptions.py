"""
shared/exceptions.py
Custom exception hierarchy for the entire application.
All domain-specific errors inherit from FraudSystemError.
"""
from __future__ import annotations


class FraudSystemError(Exception):
    """Base exception for all application errors."""
    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, detail: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


# ---------------------------------------------------------------------------
# Authentication & Authorisation
# ---------------------------------------------------------------------------
class AuthenticationError(FraudSystemError):
    status_code = 401
    error_code = "AUTHENTICATION_FAILED"


class AuthorizationError(FraudSystemError):
    status_code = 403
    error_code = "INSUFFICIENT_PERMISSIONS"


class TokenExpiredError(AuthenticationError):
    error_code = "TOKEN_EXPIRED"


# ---------------------------------------------------------------------------
# Fraud Engine
# ---------------------------------------------------------------------------
class FraudEngineError(FraudSystemError):
    status_code = 500
    error_code = "FRAUD_ENGINE_ERROR"


class ModelNotFoundError(FraudEngineError):
    status_code = 404
    error_code = "MODEL_NOT_FOUND"


class ModelLoadError(FraudEngineError):
    error_code = "MODEL_LOAD_FAILED"


class FeatureEngineeringError(FraudEngineError):
    error_code = "FEATURE_ENGINEERING_FAILED"


# ---------------------------------------------------------------------------
# Investigation / RAG
# ---------------------------------------------------------------------------
class InvestigationError(FraudSystemError):
    status_code = 500
    error_code = "INVESTIGATION_ERROR"


class RAGError(InvestigationError):
    error_code = "RAG_RETRIEVAL_FAILED"


class VectorStoreError(RAGError):
    error_code = "VECTOR_STORE_ERROR"


class PIIError(InvestigationError):
    error_code = "PII_PROCESSING_ERROR"


class ComplianceError(InvestigationError):
    status_code = 422
    error_code = "COMPLIANCE_VALIDATION_FAILED"


class AgentError(InvestigationError):
    error_code = "AGENT_EXECUTION_FAILED"


class LLMError(InvestigationError):
    error_code = "LLM_INVOCATION_FAILED"


# ---------------------------------------------------------------------------
# Platform
# ---------------------------------------------------------------------------
class DatabaseError(FraudSystemError):
    error_code = "DATABASE_ERROR"


class MessageBusError(FraudSystemError):
    error_code = "MESSAGE_BUS_ERROR"


class NotFoundError(FraudSystemError):
    status_code = 404
    error_code = "NOT_FOUND"


class ValidationError(FraudSystemError):
    status_code = 422
    error_code = "VALIDATION_ERROR"


class RateLimitError(FraudSystemError):
    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"
