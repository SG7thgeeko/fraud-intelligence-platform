"""
gateway/main.py
FastAPI application entry point — the API gateway for the fraud detection system.

Startup sequence:
  1. Setup structured logging
  2. Connect to message bus (RabbitMQ or local fallback)
  3. Create database tables (if not using Alembic migrations)
  4. Register RabbitMQ consumers (notification + audit handlers)
  5. Mount all API routers
  6. Start WebSocket handler

Shutdown sequence:
  1. Disconnect message bus
  2. Dispose database engine
"""
from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.platform.config.loader import get_settings
from app.platform.logging.config import setup_logging
from app.shared.exceptions import FraudSystemError

# ─────────────────────────────────────────────────────────────────────────────
# Application Setup
# ─────────────────────────────────────────────────────────────────────────────

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown logic."""
    logger.info("🚀 Fraud Detection System starting up...")

    # 1. Connect to message bus
    from app.platform.messaging.bus import init_message_bus
    bus = await init_message_bus(use_rabbitmq=True)
    app.state.bus = bus

    # 2. Database tables (idempotent — safe to call on every startup)
    try:
        from app.platform.database.session import create_all_tables
        await create_all_tables()
        logger.info("✅ Database tables ready")
    except Exception as e:
        logger.error("Database table creation failed", extra={"error": str(e)})

    # 3. Register message consumers
    from app.platform.notifications.service import notification_handler
    from app.platform.audit.service import audit_handler
    rmq = settings.rabbitmq
    await bus.subscribe(
        rmq.queues["notification_send"].name,
        notification_handler,
        routing_key=rmq.queues["notification_send"].routing_key,
    )
    await bus.subscribe(
        rmq.queues["audit_write"].name,
        audit_handler,
        routing_key=rmq.queues["audit_write"].routing_key,
    )
    logger.info("✅ Message consumers registered")

    logger.info(
        "✅ Application ready",
        extra={
            "environment": settings.app_env,
            "message_bus": type(bus).__name__,
        },
    )

    yield  # Application runs here

    # ─── Shutdown ────────────────────────────────────────────────────────────
    logger.info("🛑 Shutting down...")
    await bus.disconnect()
    from app.platform.database.session import dispose_engine
    await dispose_engine()
    logger.info("✅ Shutdown complete")


# ─────────────────────────────────────────────────────────────────────────────
# FastAPI Application
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Hybrid Financial Fraud Detection & Intelligent Context Audit System",
    description=(
        "Enterprise-grade fraud detection platform with ML scoring, SHAP explainability, "
        "hybrid RAG investigation, LangGraph multi-agent orchestration, and human-in-the-loop review."
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ─────────────────────────────────────────────────────────────────────────────
# Middleware
# ─────────────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Attach a unique request ID to every request for distributed tracing."""
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# ─────────────────────────────────────────────────────────────────────────────
# Exception Handlers
# ─────────────────────────────────────────────────────────────────────────────

@app.exception_handler(FraudSystemError)
async def fraud_system_error_handler(request: Request, exc: FraudSystemError):
    logger.error(
        "Application error",
        extra={
            "error_code": exc.error_code,
            "message": exc.message,
            "path": str(request.url),
        },
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.error_code,
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception", extra={"error": str(exc)}, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error_code": "INTERNAL_ERROR", "message": "An unexpected error occurred."},
    )


# ─────────────────────────────────────────────────────────────────────────────
# API Routers
# ─────────────────────────────────────────────────────────────────────────────

from app.gateway.routes import auth, transactions, investigations, audit, monitoring  # noqa: E402

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["Transactions"])
app.include_router(investigations.router, prefix="/api/v1/investigations", tags=["Investigations"])
app.include_router(audit.router, prefix="/api/v1/audit", tags=["Audit Trail"])
app.include_router(monitoring.router, prefix="/api/v1/monitoring", tags=["Monitoring"])


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket Endpoint
# ─────────────────────────────────────────────────────────────────────────────

from app.gateway.websocket.handler import manager  # noqa: E402


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """
    Real-time WebSocket connection for analyst notifications.
    Client sends: {"type": "ping"}
    Server sends: {"type": "investigation.progress", "data": {...}}
                  {"type": "review.required", "data": {...}}
                  {"type": "investigation.completed", "data": {...}}
    """
    role = websocket.query_params.get("role", "fraud_analyst")
    await manager.connect(websocket, client_id, role)
    try:
        # Send initial connection acknowledgement
        await manager.send_to_client(client_id, {
            "type": "connected",
            "data": {"client_id": client_id, "message": "Connected to fraud detection system"},
        })

        while True:
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await manager.send_to_client(client_id, {"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error("WebSocket error", extra={"client_id": client_id, "error": str(e)})
        manager.disconnect(client_id)


# ─────────────────────────────────────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for load balancers and Docker health checks."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "environment": settings.app_env,
        "websocket_clients": manager.connected_count,
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "name": "Hybrid Financial Fraud Detection API",
        "version": "1.0.0",
        "docs": "/api/docs",
    }
