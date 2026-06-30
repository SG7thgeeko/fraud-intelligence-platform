"""
platform/messaging/rabbitmq_bus.py
aio-pika RabbitMQ implementation of the MessageBus interface.
All topology (exchange name, queue names, routing keys) is read from config.
"""
from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
from typing import Any, Callable, Coroutine

import aio_pika
import aio_pika.abc
from aio_pika import ExchangeType, Message, connect_robust

from app.platform.messaging.bus import MessageBus, MessageHandler

logger = logging.getLogger(__name__)


class RabbitMQBus(MessageBus):
    """
    Production RabbitMQ message bus using aio-pika.
    Connects to the exchange defined in config/rabbitmq.yaml.
    Supports durable queues, explicit ack, and dead-letter routing.
    """

    def __init__(self, url: str) -> None:
        self._url = url
        self._connection: aio_pika.abc.AbstractRobustConnection | None = None
        self._channel: aio_pika.abc.AbstractChannel | None = None
        self._exchange: aio_pika.abc.AbstractExchange | None = None
        self._exchange_name = "fraud_detection"
        self._consumer_tasks: list[asyncio.Task] = []

    async def connect(self) -> None:
        """Establish a robust connection (auto-reconnects on failure)."""
        self._connection = await connect_robust(
            self._url,
            timeout=10,
        )
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=1)

        # Declare the main exchange
        self._exchange = await self._channel.declare_exchange(
            self._exchange_name,
            ExchangeType.DIRECT,
            durable=True,
        )

        # Declare the dead-letter exchange
        await self._channel.declare_exchange(
            f"{self._exchange_name}.dlx",
            ExchangeType.FANOUT,
            durable=True,
        )

        logger.info("RabbitMQ connected", extra={"exchange": self._exchange_name})

    async def disconnect(self) -> None:
        """Cancel consumer tasks and close connections cleanly."""
        for task in self._consumer_tasks:
            task.cancel()
        if self._connection and not self._connection.is_closed:
            await self._connection.close()
        logger.info("RabbitMQ disconnected")

    async def publish(self, event: Any, routing_key: str) -> None:
        """
        Serialise event dataclass to JSON and publish to the exchange.
        Messages are persistent (delivery_mode=2) — survive broker restart.
        """
        if self._exchange is None:
            raise RuntimeError("RabbitMQ not connected. Call connect() first.")

        if dataclasses.is_dataclass(event):
            body = json.dumps(dataclasses.asdict(event), default=str).encode()
        elif isinstance(event, dict):
            body = json.dumps(event, default=str).encode()
        else:
            body = json.dumps({"data": str(event)}).encode()

        message = Message(
            body=body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )

        await self._exchange.publish(message, routing_key=routing_key)
        logger.debug(
            "Published event",
            extra={"routing_key": routing_key, "size_bytes": len(body)},
        )

    async def subscribe(
        self,
        queue_name: str,
        handler: MessageHandler,
        routing_key: str | None = None,
    ) -> None:
        """
        Declare a durable queue, bind it to the exchange, and start consuming.
        Messages are explicitly acknowledged after successful handler execution.
        Failed messages are sent to the dead-letter exchange.
        """
        if self._channel is None or self._exchange is None:
            raise RuntimeError("RabbitMQ not connected.")

        rk = routing_key or queue_name

        # Declare queue with dead-letter exchange routing
        queue = await self._channel.declare_queue(
            queue_name,
            durable=True,
            arguments={
                "x-dead-letter-exchange": f"{self._exchange_name}.dlx",
            },
        )
        await queue.bind(self._exchange, routing_key=rk)

        async def _consume(message: aio_pika.abc.AbstractIncomingMessage) -> None:
            async with message.process(requeue=False):
                try:
                    payload = json.loads(message.body.decode())
                    await handler(payload)
                except Exception as exc:
                    logger.error(
                        "Message handler failed",
                        extra={
                            "queue": queue_name,
                            "routing_key": rk,
                            "error": str(exc),
                        },
                        exc_info=True,
                    )
                    raise  # Will trigger dead-lettering

        task = asyncio.create_task(queue.consume(_consume))
        self._consumer_tasks.append(task)
        logger.info("RabbitMQ consumer registered", extra={"queue": queue_name, "routing_key": rk})
