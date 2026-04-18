"""Общая модель события, разделяемая между сервисами."""
from uuid import UUID

from pydantic import BaseModel


class UserCreatedEvent(BaseModel):
    """Событие, публикуемое user-service при создании нового пользователя."""

    id: UUID
    email: str
    name: str
