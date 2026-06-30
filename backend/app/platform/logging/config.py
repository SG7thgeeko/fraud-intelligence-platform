"""
platform/logging/config.py
Structured JSON logging setup. Every domain writes to its own log file
AND to stdout. All log records are JSON objects for easy parsing.
"""
from __future__ import annotations

import logging
import logging.config
import sys
from pathlib import Path

# Root log directory — always relative to the project root
LOG_DIR = Path(__file__).resolve().parents[5] / "logs"


class JSONFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        import json
        import traceback

        log_obj = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S.%f"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Include extra fields attached to the log record (e.g., request_id, job_id)
        for key, val in record.__dict__.items():
            if key not in (
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "exc_info", "exc_text", "stack_info",
                "lineno", "funcName", "created", "msecs", "relativeCreated",
                "thread", "threadName", "processName", "process", "message",
            ):
                log_obj[key] = val

        if record.exc_info:
            log_obj["exception"] = traceback.format_exception(*record.exc_info)

        return json.dumps(log_obj, default=str)


def _make_file_handler(domain: str, level: str = "DEBUG") -> logging.FileHandler:
    """Create a rotating file handler for a specific domain."""
    domain_dir = LOG_DIR / domain
    domain_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(domain_dir / "app.log", encoding="utf-8")
    handler.setLevel(level)
    handler.setFormatter(JSONFormatter())
    return handler


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure structured JSON logging for all application domains.
    Call once at application startup.
    """
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Console handler — also JSON in production, readable text in development
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(JSONFormatter())

    # Domain-specific file handlers
    domain_handlers = {
        "api": _make_file_handler("api"),
        "agents": _make_file_handler("agents"),
        "ml": _make_file_handler("ml"),
        "rag": _make_file_handler("rag"),
        "audit": _make_file_handler("audit"),
        "security": _make_file_handler("security"),
    }

    # Root logger — catches everything not explicitly routed
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    root_logger.addHandler(console_handler)

    # Domain loggers — named by bounded context
    domain_logger_map = {
        "app.gateway": domain_handlers["api"],
        "app.fraud_engine": domain_handlers["ml"],
        "app.investigation.agents": domain_handlers["agents"],
        "app.investigation.rag": domain_handlers["rag"],
        "app.platform.audit": domain_handlers["audit"],
        "app.gateway.auth": domain_handlers["security"],
        "app.gateway.middleware": domain_handlers["security"],
    }

    for logger_name, handler in domain_logger_map.items():
        logger = logging.getLogger(logger_name)
        logger.addHandler(handler)
        logger.addHandler(console_handler)
        logger.propagate = False  # Don't bubble to root logger

    # Silence noisy third-party loggers
    for noisy in ("uvicorn.access", "sqlalchemy.engine", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a named logger. Use the module __name__ as the logger name."""
    return logging.getLogger(name)
