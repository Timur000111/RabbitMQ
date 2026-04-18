"""notification-service — подписывается на очередь RabbitMQ
и логирует входящие события о создании пользователей.

Минимальный HTTP-эндпоинт /health сделан для того, чтобы приложение
можно было удобно крутить как FastAPI-сервис (и, например, в контейнере
оркестратора проверять его здоровье).
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .consumer import consumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Стартуем RabbitMQ consumer при запуске приложения."""
    await consumer.start()
    yield
    await consumer.stop()


app = FastAPI(title="notification-service", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
