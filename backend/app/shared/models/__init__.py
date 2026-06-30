"""
shared/models/__init__.py
Central import — ensures all ORM models are registered with SQLAlchemy
metadata before create_all() or Alembic autogenerate runs.
"""
from app.shared.models.customer import Customer
from app.shared.models.transaction import Transaction
from app.shared.models.device import Device
from app.shared.models.dispute import Dispute
from app.shared.models.merchant import Merchant
from app.shared.models.blacklist import Blacklist
from app.shared.models.feature_store import FeatureStore
from app.shared.models.audit import AuditTrail
from app.platform.jobs.models import Job
from app.platform.events.models import EventLog
from app.gateway.auth.models import User


def import_all_models() -> None:
    """
    Call this function before Base.metadata.create_all() to ensure
    all models are imported and registered.
    This function is intentionally a no-op — the imports above do the work.
    """
    pass


__all__ = [
    "Customer",
    "Transaction",
    "Device",
    "Dispute",
    "Merchant",
    "Blacklist",
    "FeatureStore",
    "AuditTrail",
    "Job",
    "EventLog",
    "User",
    "import_all_models",
]
