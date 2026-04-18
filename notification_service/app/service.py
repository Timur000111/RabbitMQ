"""Сервис отправки уведомлений.

В рамках лабораторной работы — простое логирование события в консоль.
В реальной системе здесь была бы отправка email/push/SMS.
"""
import logging

from shared_contracts.events import UserCreatedEvent

logger = logging.getLogger(__name__)


class NotificationService:
    def send_notification(self, event: UserCreatedEvent) -> None:
        logger.info(
            "📧 Отправляем приветственное письмо: user_id=%s, email=%s, name=%s",
            event.id,
            event.email,
            event.name,
        )


notification_service = NotificationService()
