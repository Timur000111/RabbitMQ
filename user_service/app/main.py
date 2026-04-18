"""user-service — REST API для работы с пользователями.

При создании нового пользователя публикует UserCreatedEvent
в RabbitMQ (event-driven communication).
"""
import logging
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, HTTPException

from .dto import UserCreateDTO, UserDTO
from .publisher import publisher
from .service import user_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Жизненный цикл приложения: поднимаем соединение с RabbitMQ на старте."""
    await publisher.connect()
    yield
    await publisher.close()


app = FastAPI(title="user-service", lifespan=lifespan)


@app.get("/users", response_model=list[UserDTO])
def get_all_users() -> list[UserDTO]:
    return user_service.get_all()


@app.get("/users/{user_id}", response_model=UserDTO)
def get_user(user_id: UUID) -> UserDTO:
    user = user_service.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/users", response_model=UserDTO, status_code=201)
async def create_user(dto: UserCreateDTO) -> UserDTO:
    return await user_service.create(dto)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
