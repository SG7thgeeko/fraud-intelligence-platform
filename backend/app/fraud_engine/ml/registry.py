"""
fraud_engine/ml/registry.py
Lightweight model registry — reads/writes models/registry.json.
The active model is loaded from disk and cached in memory.
No external MLflow dependency required.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib

logger = logging.getLogger(__name__)

# Registry file is always at project root / models / registry.json
MODELS_DIR = Path(__file__).resolve().parents[5] / "models"
REGISTRY_FILE = MODELS_DIR / "registry.json"


class ModelRegistry:
    """
    Manages versioned ML models stored on disk.
    Provides load, register, promote, and list operations.
    The active model is the single model where is_active=true.
    """

    def __init__(self) -> None:
        self._registry: dict[str, Any] = {}
        self._active_model_cache: Any = None
        self._active_model_id: str = ""
        self._load_registry()

    def _load_registry(self) -> None:
        if not REGISTRY_FILE.exists():
            logger.warning("Registry file not found — using empty registry", extra={"path": str(REGISTRY_FILE)})
            self._registry = {"models": [], "active_model": ""}
            return
        with open(REGISTRY_FILE, encoding="utf-8") as f:
            self._registry = json.load(f)
        logger.info("Model registry loaded", extra={"active_model": self._registry.get("active_model")})

    def _save_registry(self) -> None:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        self._registry["last_updated"] = datetime.now(timezone.utc).isoformat()
        with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
            json.dump(self._registry, f, indent=2)

    def get_active_model_id(self) -> str:
        return self._registry.get("active_model", "")

    def get_model_metadata(self, model_id: str) -> dict | None:
        for m in self._registry.get("models", []):
            if m["id"] == model_id:
                return m
        return None

    def get_active_metadata(self) -> dict | None:
        return self.get_model_metadata(self.get_active_model_id())

    def load_active_model(self) -> Any:
        """
        Load the active model from disk. Returns cached instance if already loaded.
        Raises ModelNotFoundError if model file does not exist.
        """
        active_id = self.get_active_model_id()
        if self._active_model_cache is not None and self._active_model_id == active_id:
            return self._active_model_cache

        meta = self.get_active_metadata()
        if not meta:
            from app.shared.exceptions import ModelNotFoundError
            raise ModelNotFoundError(f"No active model found in registry. Run scripts/train.ps1 first.")

        model_path = MODELS_DIR / Path(meta["file"]).name
        if not model_path.exists():
            from app.shared.exceptions import ModelNotFoundError
            raise ModelNotFoundError(
                f"Model file not found: {model_path}. Run scripts/train.ps1 to train and register models."
            )

        logger.info("Loading model from disk", extra={"model_id": active_id, "path": str(model_path)})
        self._active_model_cache = joblib.load(model_path)
        self._active_model_id = active_id
        return self._active_model_cache

    def register(
        self,
        model_id: str,
        algorithm: str,
        model_object: Any,
        metrics: dict[str, float],
        hyperparameters: dict,
        training_dataset: str,
        feature_version: str = "v1",
        notes: str = "",
    ) -> str:
        """Save a trained model to disk and register it in the registry."""
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        model_file = MODELS_DIR / f"{model_id}.joblib"
        joblib.dump(model_object, model_file, compress=3)

        entry = {
            "id": model_id,
            "name": f"{algorithm} — {model_id}",
            "algorithm": algorithm,
            "file": f"models/{model_id}.joblib",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "training_dataset": training_dataset,
            "feature_version": feature_version,
            "is_active": False,
            "metrics": metrics,
            "hyperparameters": hyperparameters,
            "notes": notes,
        }

        # Update existing entry or add new
        models = self._registry.setdefault("models", [])
        for i, m in enumerate(models):
            if m["id"] == model_id:
                models[i] = entry
                break
        else:
            models.append(entry)

        self._save_registry()
        logger.info("Model registered", extra={"model_id": model_id, "metrics": metrics})
        return model_id

    def promote(self, model_id: str) -> None:
        """Set a model as active. Demotes all others."""
        models = self._registry.get("models", [])
        found = False
        for m in models:
            m["is_active"] = m["id"] == model_id
            if m["id"] == model_id:
                found = True

        if not found:
            from app.shared.exceptions import ModelNotFoundError
            raise ModelNotFoundError(f"Model '{model_id}' not found in registry.")

        self._registry["active_model"] = model_id
        self._active_model_cache = None  # Force reload on next access
        self._save_registry()
        logger.info("Model promoted to active", extra={"model_id": model_id})

    def list_models(self) -> list[dict]:
        return self._registry.get("models", [])


# Module-level singleton
_registry_instance: ModelRegistry | None = None


def get_registry() -> ModelRegistry:
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = ModelRegistry()
    return _registry_instance
