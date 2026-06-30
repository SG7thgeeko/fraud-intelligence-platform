"""
gateway/websocket/handler.py
WebSocket connection manager.
Broadcasts real-time notifications to all connected analyst clients.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages all active WebSocket connections."""

    def __init__(self) -> None:
        # Active connections keyed by client_id
        self._connections: dict[str, WebSocket] = {}
        # Role map for targeted broadcasting
        self._roles: dict[str, str] = {}

    async def connect(self, websocket: WebSocket, client_id: str, role: str = "fraud_analyst") -> None:
        await websocket.accept()
        self._connections[client_id] = websocket
        self._roles[client_id] = role
        logger.info("WebSocket connected", extra={"client_id": client_id, "role": role})

    def disconnect(self, client_id: str) -> None:
        self._connections.pop(client_id, None)
        self._roles.pop(client_id, None)
        logger.info("WebSocket disconnected", extra={"client_id": client_id})

    async def send_to_client(self, client_id: str, message: dict[str, Any]) -> None:
        """Send a message to a specific client."""
        ws = self._connections.get(client_id)
        if ws:
            try:
                await ws.send_text(json.dumps(message))
            except Exception as e:
                logger.warning("WebSocket send failed", extra={"client_id": client_id, "error": str(e)})
                self.disconnect(client_id)

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast a message to all connected clients."""
        disconnected = []
        for client_id, ws in list(self._connections.items()):
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                disconnected.append(client_id)

        for client_id in disconnected:
            self.disconnect(client_id)

        if self._connections:
            logger.debug(
                "WebSocket broadcast",
                extra={"recipients": len(self._connections), "event_type": message.get("type")},
            )

    async def broadcast_to_role(self, role: str, message: dict[str, Any]) -> None:
        """Broadcast to all clients with a specific role."""
        target_clients = [cid for cid, r in self._roles.items() if r == role]
        for client_id in target_clients:
            await self.send_to_client(client_id, message)

    @property
    def connected_count(self) -> int:
        return len(self._connections)


# Module-level singleton — shared across all WebSocket endpoint handlers
manager = ConnectionManager()
