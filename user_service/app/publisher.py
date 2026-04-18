"""Publisher событий для user-service.

Аналог UserEventPublisher.java из референс-проекта. Отвечает за
отправку событий в topic-обменник `user.exchange`.
"""
import asyncio
import logging
from typing import Optional

import aio_pika
from aio_pika.abc import AbstractRobustConnection, AbstractRobustChannel

from shared_contracts.events import UserCreatedEvent
from shared_contracts.rabbit_config import (
    USER_CREATED_ROUTING_KEY,
    USER_EXCHANGE,
    get_rabbitmq_url,
)

logger = logging.getLogger(__name__)


class UserEventPublisher:
    """Обёртка над соединением с RabbitMQ для публикации событий."""

    def __init__(self) -> None:
        self._connection: Optional[AbstractRobustConnection] = None
        self._channel: Optional[AbstractRobustChannel] = None
        self._exchange: Optional[aio_pika.abc.AbstractExchange] = None

    async def connect(self, max_retries: int = 30, delay: float = 2.0) -> None:
        """Устанавливает соединение и декларирует обменник и очередь.

        Вызывается один раз при старте приложения. Делает несколько
        попыток подключения — это нужно, когда сервис стартует в Docker
        одновременно с RabbitMQ, которому требуется время на инициализацию.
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

        # объявляем обменник и очередь, биндим их между собой —
        # это гарантирует, что они существуют независимо от того,
        # кто стартовал первым: producer или consumer
        self._exchange = await self._channel.declare_exchange(
            USER_EXCHANGE,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        queue = await self._channel.declare_queue("user.events", durable=True)
        await queue.bind(self._exchange, routing_key="user.#")

        logger.info("RabbitMQ publisher connected, exchange='%s'", USER_EXCHANGE)

    async def close(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            await self._connection.close()
            logger.info("RabbitMQ publisher connection closed")

    async def publish_user_created(self, event: UserCreatedEvent) -> None:
        """Публикует событие создания пользователя."""
        if self._exchange is None:
            raise RuntimeError("Publisher is not connected. Call connect() first.")

        message = aio_pika.Message(
            body=event.model_dump_json().encode("utf-8"),
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await self._exchange.publish(message, routing_key=USER_CREATED_ROUTING_KEY)
        logger.info(
            "Published UserCreatedEvent: id=%s, routing_key=%s",
            event.id,
            USER_CREATED_ROUTING_KEY,
        )


# единый инстанс паблишера для всего приложения
publisher = UserEventPublisher()
