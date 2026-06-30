"""
platform/config/loader.py
Loads all YAML configuration files from the config/ directory into typed
dataclasses. No hardcoded values anywhere in the application.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# Load .env into os.environ before anything else
load_dotenv()

# Root config directory — always relative to the project root
CONFIG_DIR = Path(__file__).resolve().parents[5] / "config"


# ---------------------------------------------------------------------------
# Risk Policy
# ---------------------------------------------------------------------------
@dataclass
class ThresholdConfig:
    max: float = 0.70


@dataclass
class InvestigateThresholdConfig:
    min: float = 0.90


@dataclass
class ReviewThresholdConfig:
    min: float = 0.70
    max: float = 0.90


@dataclass
class ThresholdsConfig:
    approve: ThresholdConfig = field(default_factory=ThresholdConfig)
    review: ReviewThresholdConfig = field(default_factory=ReviewThresholdConfig)
    investigate: InvestigateThresholdConfig = field(default_factory=InvestigateThresholdConfig)


@dataclass
class DecisionEngineConfig:
    thresholds: ThresholdsConfig = field(default_factory=ThresholdsConfig)


@dataclass
class RiskPolicyConfig:
    decision_engine: DecisionEngineConfig = field(default_factory=DecisionEngineConfig)


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------
@dataclass
class DenseConfig:
    weight: float = 0.6
    similarity_threshold: float = 0.30


@dataclass
class KeywordConfig:
    weight: float = 0.4
    k1: float = 1.5
    b: float = 0.75


@dataclass
class RerankerConfig:
    k: int = 60


@dataclass
class ChunkingConfig:
    chunk_size: int = 512
    chunk_overlap: int = 64
    min_chunk_size: int = 100


@dataclass
class RetrievalConfig:
    top_k: int = 5
    candidate_multiplier: int = 3
    dense: DenseConfig = field(default_factory=DenseConfig)
    keyword: KeywordConfig = field(default_factory=KeywordConfig)
    reranker: RerankerConfig = field(default_factory=RerankerConfig)


@dataclass
class RetrievalSettings:
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    chunking: ChunkingConfig = field(default_factory=ChunkingConfig)


# ---------------------------------------------------------------------------
# RabbitMQ
# ---------------------------------------------------------------------------
@dataclass
class QueueConfig:
    name: str = ""
    routing_key: str = ""
    durable: bool = True
    description: str = ""


@dataclass
class ExchangeConfig:
    name: str = "fraud_detection"
    type: str = "direct"
    durable: bool = True


@dataclass
class ConsumerConfig:
    prefetch_count: int = 1
    auto_ack: bool = False


@dataclass
class RetryConfig:
    max_attempts: int = 3
    initial_delay_ms: int = 1000
    backoff_multiplier: float = 2.0
    dead_letter_exchange: str = "fraud_detection.dlx"


@dataclass
class RabbitMQSettings:
    exchange: ExchangeConfig = field(default_factory=ExchangeConfig)
    queues: dict[str, QueueConfig] = field(default_factory=dict)
    consumer: ConsumerConfig = field(default_factory=ConsumerConfig)
    retry: RetryConfig = field(default_factory=RetryConfig)


# ---------------------------------------------------------------------------
# LLM
# ---------------------------------------------------------------------------
@dataclass
class OllamaConfig:
    base_url: str = "http://localhost:11434"
    model: str = "qwen2.5:7b-instruct-q4_K_M"
    temperature: float = 0.1
    max_tokens: int = 2048
    timeout_seconds: int = 120
    keep_alive: str = "5m"


@dataclass
class FallbackConfig:
    enabled: bool = True
    mode: str = "template"


@dataclass
class EmbeddingsConfig:
    model: str = "all-MiniLM-L6-v2"
    dimension: int = 384
    batch_size: int = 32
    cache_enabled: bool = True


@dataclass
class LLMSettings:
    provider: str = "ollama"
    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    fallback: FallbackConfig = field(default_factory=FallbackConfig)
    embeddings: EmbeddingsConfig = field(default_factory=EmbeddingsConfig)


# ---------------------------------------------------------------------------
# Master Settings
# ---------------------------------------------------------------------------
@dataclass
class Settings:
    # Database
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "postgresql+asyncpg://fraud_user:fraud_password_change_me@localhost:5432/fraud_detection",
        )
    )
    # Redis
    redis_url: str = field(
        default_factory=lambda: os.getenv("REDIS_URL", "redis://localhost:6379/0")
    )
    # RabbitMQ
    rabbitmq_url: str = field(
        default_factory=lambda: os.getenv(
            "RABBITMQ_URL",
            "amqp://fraud_user:fraud_rabbitmq_change_me@localhost:5672/",
        )
    )
    # Auth
    secret_key: str = field(
        default_factory=lambda: os.getenv("SECRET_KEY", "change-me-to-a-long-secret")
    )
    jwt_secret_key: str = field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY", "change-me-jwt-secret")
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    # App
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    debug: bool = field(default_factory=lambda: os.getenv("DEBUG", "true").lower() == "true")
    cors_origins: list[str] = field(
        default_factory=lambda: os.getenv(
            "CORS_ORIGINS", "http://localhost:4200"
        ).split(",")
    )
    rate_limit_per_minute: int = field(
        default_factory=lambda: int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    )
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    # Loaded from YAML files
    risk_policy: RiskPolicyConfig = field(default_factory=RiskPolicyConfig)
    retrieval: RetrievalSettings = field(default_factory=RetrievalSettings)
    rabbitmq: RabbitMQSettings = field(default_factory=RabbitMQSettings)
    llm: LLMSettings = field(default_factory=LLMSettings)


def _load_yaml(filename: str) -> dict[str, Any]:
    """Load a YAML file from the config directory."""
    path = CONFIG_DIR / filename
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _build_rabbitmq_settings(raw: dict) -> RabbitMQSettings:
    rmq = raw.get("rabbitmq", {})
    exchange_raw = rmq.get("exchange", {})
    queues_raw = rmq.get("queues", {})
    consumer_raw = rmq.get("consumer", {})
    retry_raw = rmq.get("retry", {})

    queues = {
        k: QueueConfig(
            name=v.get("name", k),
            routing_key=v.get("routing_key", k),
            durable=v.get("durable", True),
            description=v.get("description", ""),
        )
        for k, v in queues_raw.items()
    }

    return RabbitMQSettings(
        exchange=ExchangeConfig(**{k: v for k, v in exchange_raw.items() if k in ExchangeConfig.__dataclass_fields__}),
        queues=queues,
        consumer=ConsumerConfig(**{k: v for k, v in consumer_raw.items() if k in ConsumerConfig.__dataclass_fields__}),
        retry=RetryConfig(**{k: v for k, v in retry_raw.items() if k in RetryConfig.__dataclass_fields__}),
    )


def _build_llm_settings(raw: dict) -> LLMSettings:
    llm_raw = raw.get("llm", {})
    ollama_raw = llm_raw.get("ollama", {})
    fallback_raw = llm_raw.get("fallback", {})
    embed_raw = raw.get("embeddings", {})

    # Override model from environment variable if set
    provider = os.getenv("LLM_PROVIDER", llm_raw.get("provider", "ollama"))
    ollama_model = os.getenv("OLLAMA_MODEL", ollama_raw.get("model", "qwen2.5:7b-instruct-q4_K_M"))
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", ollama_raw.get("base_url", "http://localhost:11434"))

    return LLMSettings(
        provider=provider,
        ollama=OllamaConfig(
            base_url=ollama_base_url,
            model=ollama_model,
            temperature=ollama_raw.get("temperature", 0.1),
            max_tokens=ollama_raw.get("max_tokens", 2048),
            timeout_seconds=ollama_raw.get("timeout_seconds", 120),
            keep_alive=ollama_raw.get("keep_alive", "5m"),
        ),
        fallback=FallbackConfig(
            enabled=fallback_raw.get("enabled", True),
            mode=fallback_raw.get("mode", "template"),
        ),
        embeddings=EmbeddingsConfig(
            model=os.getenv("EMBEDDING_MODEL", embed_raw.get("model", "all-MiniLM-L6-v2")),
            dimension=int(os.getenv("EMBEDDING_DIMENSION", embed_raw.get("dimension", 384))),
            batch_size=embed_raw.get("batch_size", 32),
            cache_enabled=embed_raw.get("cache_enabled", True),
        ),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Load and cache application settings.
    Called once at startup; cached for the process lifetime.
    """
    risk_raw = _load_yaml("risk_policy.yaml")
    retrieval_raw = _load_yaml("retrieval.yaml")
    rabbitmq_raw = _load_yaml("rabbitmq.yaml")
    llm_raw = _load_yaml("llm.yaml")

    # Parse risk policy thresholds
    de_raw = risk_raw.get("decision_engine", {}).get("thresholds", {})
    thresholds = ThresholdsConfig(
        approve=ThresholdConfig(max=de_raw.get("approve", {}).get("max", 0.70)),
        review=ReviewThresholdConfig(
            min=de_raw.get("review", {}).get("min", 0.70),
            max=de_raw.get("review", {}).get("max", 0.90),
        ),
        investigate=InvestigateThresholdConfig(
            min=de_raw.get("investigate", {}).get("min", 0.90)
        ),
    )

    # Parse retrieval settings
    r = retrieval_raw.get("retrieval", {})
    retrieval = RetrievalSettings(
        retrieval=RetrievalConfig(
            top_k=r.get("top_k", 5),
            candidate_multiplier=r.get("candidate_multiplier", 3),
            dense=DenseConfig(**{k: v for k, v in r.get("dense", {}).items() if k in DenseConfig.__dataclass_fields__}),
            keyword=KeywordConfig(**{k: v for k, v in r.get("keyword", {}).items() if k in KeywordConfig.__dataclass_fields__}),
            reranker=RerankerConfig(**{k: v for k, v in r.get("reranker", {}).items() if k in RerankerConfig.__dataclass_fields__}),
        ),
        chunking=ChunkingConfig(**{k: v for k, v in retrieval_raw.get("chunking", {}).items() if k in ChunkingConfig.__dataclass_fields__}),
    )

    return Settings(
        risk_policy=RiskPolicyConfig(
            decision_engine=DecisionEngineConfig(thresholds=thresholds)
        ),
        retrieval=retrieval,
        rabbitmq=_build_rabbitmq_settings(rabbitmq_raw),
        llm=_build_llm_settings({**llm_raw}),
    )
