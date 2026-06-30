"""
gateway/routes/transactions.py
Transaction ingestion and scoring endpoints.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.fraud_engine.features.engineer import engineer_features
from app.fraud_engine.ml.explainer import explain_prediction, shap_to_dict
from app.fraud_engine.ml.predictor import get_predictor
from app.fraud_engine.decision.engine import get_decision_engine
from app.gateway.auth.rbac import AnalystUser
from app.platform.database.session import get_db_dependency
from app.platform.messaging.bus import get_message_bus
from app.platform.messaging.events import (
    TransactionScoredEvent,
    InvestigationTriggeredEvent,
    AuditWriteEvent,
)
from app.shared.models.transaction import Transaction
from app.shared.models.customer import Customer
from app.shared.models.device import Device
from app.shared.models.merchant import Merchant
from app.shared.models.blacklist import Blacklist
from app.shared.exceptions import NotFoundError

router = APIRouter()
logger = logging.getLogger(__name__)


# ─── Schemas ─────────────────────────────────────────────────────────────────

class TransactionSubmitRequest(BaseModel):
    customer_id: str
    merchant_id: str | None = None
    device_id: str | None = None
    amount: float = Field(gt=0, description="Transaction amount in INR")
    currency: str = Field(default="INR", max_length=10)
    payment_method: str = Field(description="UPI | CARD | NETBANKING | WALLET")
    ip_address: str | None = None
    location_country: str | None = None
    location_city: str | None = None
    is_foreign: bool = False


class FraudScoreResponse(BaseModel):
    transaction_id: str
    fraud_score: float
    fraud_label: int
    decision: str
    rationale: str
    shap_features: list[dict]
    model_version: str
    job_id: str
    status: str


class TransactionListResponse(BaseModel):
    transactions: list[dict]
    total: int
    page: int
    page_size: int


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/score", response_model=FraudScoreResponse, status_code=201)
async def score_transaction(
    request: TransactionSubmitRequest,
    background_tasks: BackgroundTasks,
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
):
    """
    Submit a transaction for fraud scoring.

    Pipeline:
    1. Save transaction to database
    2. Load customer, device, merchant context
    3. Engineer features
    4. ML inference + SHAP
    5. Decision engine routing
    6. Publish TransactionScoredEvent to RabbitMQ
    7. Publish InvestigationTriggeredEvent if decision = INVESTIGATE
    """
    job_id = str(uuid.uuid4())
    request_id = str(uuid.uuid4())

    logger.info(
        "Transaction scoring request",
        extra={"customer_id": request.customer_id, "amount": request.amount, "job_id": job_id},
    )

    # --- Fetch customer ---
    customer_result = await db.execute(
        select(Customer).where(Customer.id == request.customer_id)
    )
    customer = customer_result.scalar_one_or_none()
    if not customer:
        raise NotFoundError(f"Customer {request.customer_id} not found.")

    # --- Fetch device (optional) ---
    device = None
    if request.device_id:
        device_result = await db.execute(
            select(Device).where(Device.device_fingerprint == request.device_id)
        )
        device = device_result.scalar_one_or_none()

    # --- Fetch merchant (optional) ---
    merchant = None
    if request.merchant_id:
        merchant_result = await db.execute(
            select(Merchant).where(Merchant.id == request.merchant_id)
        )
        merchant = merchant_result.scalar_one_or_none()

    # --- Check IP blacklist ---
    is_ip_blacklisted = False
    if request.ip_address:
        bl_result = await db.execute(
            select(Blacklist).where(
                Blacklist.type == "IP",
                Blacklist.value == request.ip_address,
                Blacklist.is_active == True,
            )
        )
        is_ip_blacklisted = bl_result.scalar_one_or_none() is not None

    # --- Save transaction ---
    transaction = Transaction(
        id=str(uuid.uuid4()),
        customer_id=customer.id,
        merchant_id=merchant.id if merchant else None,
        device_id=request.device_id,
        amount=request.amount,
        currency=request.currency,
        transaction_timestamp=datetime.now(timezone.utc),
        payment_method=request.payment_method,
        ip_address=request.ip_address,
        location_country=request.location_country,
        location_city=request.location_city,
        is_foreign=request.is_foreign,
        status="PENDING",
    )
    db.add(transaction)
    await db.flush()  # Get transaction.id before commit

    # --- Feature engineering ---
    features = engineer_features(
        transaction={
            "amount": transaction.amount,
            "transaction_timestamp": transaction.transaction_timestamp,
            "payment_method": transaction.payment_method,
            "is_foreign": transaction.is_foreign,
        },
        customer={
            "risk_category": customer.risk_category,
            "previous_fraud_count": customer.previous_fraud_count,
        },
        device={
            "trust_score": device.trust_score if device else 0.8,
            "is_vpn": device.is_vpn if device else False,
            "is_tor": device.is_tor if device else False,
            "is_rooted": device.is_rooted if device else False,
            "tx_velocity_24h": device.tx_velocity_24h if device else 0,
        } if device else None,
        merchant={
            "risk_tier": merchant.risk_tier if merchant else "MEDIUM",
            "is_blacklisted": merchant.is_blacklisted if merchant else False,
        } if merchant else None,
        is_ip_blacklisted=is_ip_blacklisted,
    )

    # --- ML inference ---
    predictor = get_predictor()
    prediction = predictor.predict(features)

    # --- SHAP explanation ---
    registry = predictor._registry
    model = registry.load_active_model()
    shap_contributions = explain_prediction(model, features, top_k=10)

    # --- Decision engine ---
    engine = get_decision_engine()
    decision_result = engine.route(
        fraud_score=prediction["fraud_score"],
        shap_contributions=shap_contributions,
    )

    # --- Update transaction record ---
    transaction.fraud_score = prediction["fraud_score"]
    transaction.fraud_label = prediction["fraud_label"]
    transaction.decision = decision_result.decision
    transaction.model_version = prediction["model_version"]
    transaction.feature_version = prediction["feature_version"]
    transaction.shap_values = shap_to_dict(shap_contributions)
    transaction.status = (
        "APPROVED" if decision_result.decision == "APPROVE"
        else "UNDER_REVIEW" if decision_result.decision == "REVIEW"
        else "INVESTIGATING"
    )

    # --- Publish events (in background) ---
    bus = get_message_bus()
    shap_dict = shap_to_dict(shap_contributions)

    scored_event = TransactionScoredEvent(
        job_id=job_id,
        request_id=request_id,
        transaction_id=transaction.id,
        customer_id=customer.id,
        fraud_score=prediction["fraud_score"],
        decision=decision_result.decision,
        shap_values=shap_dict,
        model_version=prediction["model_version"],
    )

    background_tasks.add_task(
        bus.publish,
        scored_event,
        routing_key="transaction.scored",
    )

    if decision_result.decision == "INVESTIGATE":
        investigate_event = InvestigationTriggeredEvent(
            job_id=job_id,
            request_id=request_id,
            transaction_id=transaction.id,
            customer_id=customer.id,
            fraud_score=prediction["fraud_score"],
            shap_values=shap_dict,
        )
        background_tasks.add_task(
            bus.publish,
            investigate_event,
            routing_key="investigation.triggered",
        )

    audit_event = AuditWriteEvent(
        job_id=job_id,
        request_id=request_id,
        transaction_id=transaction.id,
        audit_data={
            "action": "TRANSACTION_SCORED",
            "fraud_score": prediction["fraud_score"],
            "decision": decision_result.decision,
            "model_version": prediction["model_version"],
            "analyst_id": current_user.id,
        },
    )
    background_tasks.add_task(bus.publish, audit_event, routing_key="audit.write")

    logger.info(
        "Transaction scored",
        extra={
            "transaction_id": transaction.id,
            "fraud_score": round(prediction["fraud_score"], 4),
            "decision": decision_result.decision,
        },
    )

    return FraudScoreResponse(
        transaction_id=transaction.id,
        fraud_score=prediction["fraud_score"],
        fraud_label=prediction["fraud_label"],
        decision=decision_result.decision,
        rationale=decision_result.rationale,
        shap_features=shap_contributions[:5],
        model_version=prediction["model_version"],
        job_id=job_id,
        status=transaction.status,
    )


@router.get("/{transaction_id}", response_model=dict)
async def get_transaction(
    transaction_id: str,
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
):
    """Get transaction details by ID."""
    result = await db.execute(select(Transaction).where(Transaction.id == transaction_id))
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise NotFoundError(f"Transaction {transaction_id} not found.")

    return {
        "id": transaction.id,
        "customer_id": transaction.customer_id,
        "amount": transaction.amount,
        "currency": transaction.currency,
        "payment_method": transaction.payment_method,
        "fraud_score": transaction.fraud_score,
        "decision": transaction.decision,
        "status": transaction.status,
        "transaction_timestamp": transaction.transaction_timestamp.isoformat() if transaction.transaction_timestamp else None,
        "shap_values": transaction.shap_values,
        "model_version": transaction.model_version,
        "investigation_id": transaction.investigation_id,
    }


@router.get("/", response_model=TransactionListResponse)
async def list_transactions(
    current_user: AnalystUser,
    db: AsyncSession = Depends(get_db_dependency),
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
):
    """List transactions with optional status filter and pagination."""
    query = select(Transaction).order_by(Transaction.created_at.desc())
    if status:
        query = query.where(Transaction.status == status)

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    transactions = result.scalars().all()

    return TransactionListResponse(
        transactions=[
            {
                "id": t.id,
                "amount": t.amount,
                "currency": t.currency,
                "payment_method": t.payment_method,
                "fraud_score": t.fraud_score,
                "decision": t.decision,
                "status": t.status,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in transactions
        ],
        total=len(transactions),
        page=page,
        page_size=page_size,
    )
