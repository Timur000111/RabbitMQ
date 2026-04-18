"""Сервис пользователей.

В рамках данной лабораторной работы (лаб №3) нас интересует только
event-driven коммуникация между сервисами, поэтому данные о
пользователях хранятся в памяти.
"""
from uuid import UUID, uuid4

from shared_contracts.events import UserCreatedEvent

from .dto import UserCreateDTO, UserDTO
from .publisher import publisher


class UserService:
    def __init__(self) -> None:
        self._users: dict[UUID, UserDTO] = {}

    def get_all(self) -> list[UserDTO]:
        return list(self._users.values())

    def get_by_id(self, user_id: UUID) -> UserDTO | None:
        return self._users.get(user_id)

    async def create(self, dto: UserCreateDTO) -> UserDTO:
        user = UserDTO(id=uuid4(), email=dto.email, name=dto.name)
        self._users[user.id] = user

        # публикуем событие о создании пользователя в RabbitMQ —
        # notification-service подхватит его из очереди и отправит уведомление
        event = UserCreatedEvent(id=user.id, email=user.email, name=user.name)
        await publisher.publish_user_created(event)

        return user


user_service = UserService()
