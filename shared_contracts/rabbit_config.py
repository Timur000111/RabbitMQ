"""Общая конфигурация RabbitMQ для всех сервисов приложения.

Аналог RabbitConfiguration.java из референс-проекта на Spring Boot:
объявляем topic-обменник `user.exchange`, связанный с очередью `user.events`
по routing key `user.#`.
"""
import os


# --- Параметры подключения ---
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")


def get_rabbitmq_url() -> str:
    """AMQP URL для подключения к брокеру."""
    return (
        f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASSWORD}"
        f"@{RABBITMQ_HOST}:{RABBITMQ_PORT}/"
    )


# --- Имена сущностей (для event-driven коммуникации между сервисами) ---
USER_EXCHANGE = "user.exchange"
USER_QUEUE = "user.events"
USER_BINDING_KEY = "user.#"          # топик-паттерн биндинга queue <-> exchange
USER_CREATED_ROUTING_KEY = "user.created"  # конкретный routing key события
