"""Consumer событий из RabbitMQ для notification-service.

Аналог EventConsumerListener.java из референс-проекта: слушает
очередь `user.events` и при появлении события вызывает
NotificationService.
"""
import asyncio
import logging
from typing import Optional

import aio_pika
from aio_pika.abc import AbstractRobustConnection, AbstractRobustChannel

from shared_contracts.events import UserCreatedEvent
from shared_contracts.rabbit_config import (
    USER_BINDING_KEY,
    USER_EXCHANGE,
    USER_QUEUE,
    get_rabbitmq_url,
)

from .service import notification_service

logger = logging.getLogger(__name__)


class EventConsumerListener:
    def __init__(self) -> None:
        self._connection: Optional[AbstractRobustConnection] = None
        self._channel: Optional[AbstractRobustChannel] = None
        self._consume_task: Optional[asyncio.Task] = None

    async def start(self, max_retries: int = 30, delay: float = 2.0) -> None:
        """Стартует consumer: подключается к RabbitMQ и подписывается на очередь.

        Делает несколько попыток подключения — это нужно, когда сервис
        стартует в Docker одновременно с RabbitMQ, которому требуется
        время на инициализацию (~15-20 секунд).
        """
        last_error: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            try:
                self._connection = await aio_pika.connect_robust(get_rabbitmq_url())
                break
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning(
                    "RabbitMQ not ready (attempt %d/%d): %s. Retrying in %.1fs...",
                    attempt,
                    max_retries,
                    exc,
                    delay,
                )
                await asyncio.sleep(delay)
        else:
            raise RuntimeError(
                f"Could not connect to RabbitMQ after {max_retries} attempts"
            ) from last_error

        self._channel = await self._connection.channel()

        # ограничиваем количество "в полёте" сообщений на одного consumer-а
        await self._channel.set_qos(prefetch_count=10)

        # декларируем обменник и очередь — если их нет, они будут созданы;
        # если уже есть (например, их создал publisher), декларация
        # вернёт существующие. Это делает порядок старта сервисов неважным.
        exchange = await self._channel.declare_exchange(
            USER_EXCHANGE,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        queue = await self._channel.declare_queue(USER_QUEUE, durable=True)
        await queue.bind(exchange, routing_key=USER_BINDING_KEY)

        await queue.consume(self._on_message)
        logger.info(
            "Consumer started: queue='%s' bound to exchange='%s' with key='%s'",
            USER_QUEUE,
            USER_EXCHANGE,
            USER_BINDING_KEY,
        )

    async def stop(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            await self._connection.close()
            logger.info("Consumer connection closed")

    @staticmethod
    async def _on_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
        """Обрабатывает одно входящее сообщение из очереди."""
        async with message.process():
            try:
                event = UserCreatedEvent.model_validate_json(message.body)
            except Exception:
                logger.exception("Failed to parse message body: %r", message.body)
                return

            logger.info(
                "Получено событие UserCreated: routing_key=%s", message.routing_key
            )
            notification_service.send_notification(event)


consumer = EventConsumerListener()
