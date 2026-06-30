"""
platform/notifications/service.py
Notification service — consumes notification.send events from RabbitMQ
and broadcasts them to connected WebSocket clients.
"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


async def notification_handler(payload: dict[str, Any]) -> None:
    """
    Handles notification.send events from the message bus.
    Broadcasts to all analyst WebSocket clients.
    """
    from app.gateway.websocket.handler import manager

    notification_type = payload.get("notification_type", "GENERIC")
    title = payload.get("title", "System Notification")
    message = payload.get("message", "")
    target_roles = payload.get("target_roles", [])
    data_payload = payload.get("payload", {})

    ws_message = {
        "type": notification_type,
        "title": title,
        "message": message,
        "data": data_payload,
    }

    if target_roles:
        for role in target_roles:
            await manager.broadcast_to_role(role, ws_message)
    else:
        await manager.broadcast(ws_message)

    logger.debug(
        "Notification dispatched",
        extra={"type": notification_type, "roles": target_roles},
    )
