"""
platform/messaging/bus.py
Abstract message bus interface.
The application always talks to this interface — never directly to RabbitMQ.
This allows switching between the RabbitMQ implementation and an in-process
local bus (for testing or when RabbitMQ is not needed) with zero code changes.
"""
from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Callable, Coroutine

logger = logging.getLogger(__name__)

# Type alias for message handler coroutines
MessageHandler = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


class MessageBus(ABC):
    """Abstract base for the event message bus."""

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the message broker."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Close all connections cleanly."""

    @abstractmethod
    async def publish(self, event: Any, routing_key: str) -> None:
        """
        Publish an event dataclass to the bus.
        The event is serialised to JSON automatically.
        """

    @abstractmethod
    async def subscribe(
        self,
        queue_name: str,
        handler: MessageHandler,
        routing_key: str | None = None,
    ) -> None:
        """Subscribe a handler coroutine to a queue."""


class LocalMessageBus(MessageBus):
    """
    In-process asyncio.Queue-based message bus.
    Used automatically when RabbitMQ is unreachable (profile: core without RabbitMQ).
    Queues are in-memory; messages are lost on process restart.
    Functionally identical interface to RabbitMQBus.
    """

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue] = {}
        self._handlers: dict[str, list[MessageHandler]] = {}
        self._worker_tasks: list[asyncio.Task] = []

    async def connect(self) -> None:
        logger.info("LocalMessageBus connected (in-process mode)")

    async def disconnect(self) -> None:
        for task in self._worker_tasks:
            task.cancel()
        logger.info("LocalMessageBus disconnected")

    async def publish(self, event: Any, routing_key: str) -> None:
        """Serialise event and put into the appropriate in-memory queue."""
        if dataclasses.is_dataclass(event):
            payload = dataclasses.asdict(event)
        elif isinstance(event, dict):
            payload = event
        else:
            payload = {"data": str(event)}

        queue = self._queues.setdefault(routing_key, asyncio.Queue())
        await queue.put(payload)
        logger.debug("LocalBus published", extra={"routing_key": routing_key, "event_type": payload.get("event_type")})

        # Immediately dispatch to any registered handlers
        if routing_key in self._handlers:
            for handler in self._handlers[routing_key]:
                asyncio.create_task(handler(payload))

    async def subscribe(
        self,
        queue_name: str,
        handler: MessageHandler,
        routing_key: str | None = None,
    ) -> None:
        key = routing_key or queue_name
        self._handlers.setdefault(key, []).append(handler)
        self._queues.setdefault(key, asyncio.Queue())
        logger.info("LocalBus subscribed", extra={"queue": queue_name, "routing_key": key})


# ---------------------------------------------------------------------------
# Singleton bus instance — resolved at startup
# ---------------------------------------------------------------------------
_bus_instance: MessageBus | None = None


def get_message_bus() -> MessageBus:
    """
    Return the active message bus singleton.
    FastAPI dependency injection: Depends(get_message_bus)
    """
    if _bus_instance is None:
        raise RuntimeError("Message bus has not been initialised. Call init_message_bus() at startup.")
    return _bus_instance


async def init_message_bus(use_rabbitmq: bool = True) -> MessageBus:
    """
    Initialise the message bus. Called once at application startup.
    If RabbitMQ is unreachable, falls back to LocalMessageBus automatically.
    """
    global _bus_instance

    if use_rabbitmq:
        try:
            from app.platform.messaging.rabbitmq_bus import RabbitMQBus
            from app.platform.config.loader import get_settings
            settings = get_settings()
            bus = RabbitMQBus(settings.rabbitmq_url)
            await bus.connect()
            _bus_instance = bus
            logger.info("Message bus: RabbitMQ connected")
            return bus
        except Exception as e:
            logger.warning(
                "RabbitMQ unavailable, falling back to LocalMessageBus",
                extra={"error": str(e)},
            )

    _bus_instance = LocalMessageBus()
    await _bus_instance.connect()
    return _bus_instance
