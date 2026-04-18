# Лабораторная работа №3 — Event-driven архитектура (RabbitMQ)

**Выполнил:** Пирумян Тимур Романович, БИВТ-23-СП3, № 24 в списке
**Стек:** Python 3.12, FastAPI, aio-pika, RabbitMQ, Docker

---

## Структура проекта

```
archapp-lab3/
├── docker-compose.yaml           # RabbitMQ + оба сервиса
├── requirements.txt
├── shared_contracts/             # общий контракт: DTO события + конфиг RabbitMQ
│   ├── events.py                 # UserCreatedEvent
│   └── rabbit_config.py          # имена exchange/queue, routing key, URL
├── user_service/                 # Producer
│   ├── Dockerfile
│   └── app/
│       ├── main.py               # FastAPI приложение
│       ├── dto.py
│       ├── service.py            # бизнес-логика (in-memory)
│       └── publisher.py          # публикует UserCreatedEvent в RabbitMQ
└── notification_service/         # Consumer
    ├── Dockerfile
    └── app/
        ├── main.py               # FastAPI приложение
        ├── service.py            # логирует уведомление
        └── consumer.py           # слушает очередь RabbitMQ
```

## Как работает event-driven коммуникация

1. Пользователь делает `POST /users` в **user-service**.
2. user-service создаёт пользователя и публикует сообщение
   `UserCreatedEvent` в topic-обменник `user.exchange`
   с routing key `user.created`.
3. RabbitMQ по binding'у `user.#` кладёт сообщение в очередь `user.events`.
4. **notification-service** подписан на `user.events` — забирает
   сообщение и логирует уведомление в консоль.

Сервисы **не знают друг о друге**, не делают синхронных HTTP-вызовов и не зависят
от доступности друг друга — это и есть суть event-driven подхода.

---

## Запуск

### Всё в Docker (рекомендуется)

```bash
docker compose up --build
```

После старта:
- **RabbitMQ UI** — http://localhost:15672 (логин/пароль: `guest`/`guest`)
- **user-service Swagger** — http://localhost:8001/docs
- **notification-service** — http://localhost:8002/docs

### Только RabbitMQ в Docker, сервисы локально

```bash
# 1. Поднять только rabbitmq
docker compose up -d rabbitmq

# 2. Установить зависимости
python -m venv .venv
source .venv/bin/activate            # (в Windows: .venv\Scripts\activate)
pip install -r requirements.txt

# 3. В двух разных терминалах:
PYTHONPATH=. uvicorn user_service.app.main:app --port 8001 --reload
PYTHONPATH=. uvicorn notification_service.app.main:app --port 8002 --reload
```

---

## Проверка работоспособности

1. Открыть Swagger user-service: http://localhost:8001/docs
2. Выполнить `POST /users` с телом:
   ```json
   {
     "email": "test@example.com",
     "name": "Тимур"
   }
   ```
3. В логах **notification-service** должно появиться:
   ```
   Получено событие UserCreated: routing_key=user.created
   📧 Отправляем приветственное письмо: user_id=..., email=test@example.com, name=Тимур
   ```

При просмотре через `docker compose logs -f notification-service`.

---

## Чек-лист к защите

### 1. Поднятый RabbitMQ
Поднимается вместе с сервисами через `docker compose up`.
UI доступна на http://localhost:15672, логин `guest` / пароль `guest`.

### 2. Сущности для ручного создания через UI (пункт 2 задания)

Эти сущности **не создаются автоматически** — их нужно создать руками через
UI админки RabbitMQ на вкладках `Exchanges` и `Queues and Streams`,
чтобы продемонстрировать работу с брокером и логику роутинга.

| Тип           | Имя                                         |
|---------------|---------------------------------------------|
| Fanout exch.  | `BIVT-23-SP3.24.fanout`                     |
| Direct exch.  | `BIVT-23-SP3.24.direct`                     |
| Topic exch.   | `BIVT-23-SP3.24.topic`                      |
| Headers exch. | `BIVT-23-SP3.24.headers`                    |
| Queue         | `queue.BIVT-23-SP3.24`                      |

**Bindings** (создаются на странице очереди или exchange'а):

| Exchange                       | Queue                    | Routing key / Arguments                           |
|--------------------------------|--------------------------|---------------------------------------------------|
| `BIVT-23-SP3.24.fanout`        | `queue.BIVT-23-SP3.24`   | (пусто)                                           |
| `BIVT-23-SP3.24.direct`        | `queue.BIVT-23-SP3.24`   | `BIVT-23-SP3.24.routing.key`                      |
| `BIVT-23-SP3.24.topic`         | `queue.BIVT-23-SP3.24`   | `BIVT-23-SP3.*.routing.key`                       |
| `BIVT-23-SP3.24.headers`       | `queue.BIVT-23-SP3.24`   | (routing key пусто) args: `group=BIVT-23-SP3`, `number=24`, `x-match=all` |

### 3. Демонстрация роутинга (скриншоты для защиты)

Через `Exchanges → <название> → Publish message` отправить:

**Fanout** — любые сообщения уходят в очередь (routing key не важен):
- сообщение 1: routing key = пусто → попадает ✅
- сообщение 2: routing key = `что.угодно` → попадает ✅

**Direct** — сообщение попадает, только если routing key совпадает точно:
- routing key `BIVT-23-SP3.24.routing.key` → попадает ✅
- routing key `other.key` → отбрасывается ❌

**Topic** — routing key проверяется по шаблону с wildcard:
- routing key `BIVT-23-SP3.24.routing.key` (под `*`) → попадает ✅
- routing key `BIVT-23-SP3.abc.routing.key` (тоже под `*`) → попадает ✅
- routing key `BIVT-23-SP3.24.extra.routing.key` (два слова вместо одного) → отбрасывается ❌

**Headers** — сравниваются заголовки (поле Headers в форме отправки):
- headers `group=BIVT-23-SP3` + `number=24` → попадает ✅
- headers только `group=BIVT-23-SP3` → отбрасывается (x-match=all) ❌

После каждой серии отправок открыть очередь `queue.BIVT-23-SP3.24`,
нажать `Get Messages` и убедиться в количестве пришедших сообщений.

### 4. Event-driven коммуникация в приложении

Реализована между `user-service` и `notification-service` через
**отдельный** обменник `user.exchange` (topic) и очередь `user.events`
с биндингом по routing key `user.#`. См. раздел «Проверка работоспособности» выше.

Этот обменник и очередь **создаются автоматически** при старте сервисов —
`aio-pika` объявляет их через `declare_exchange` / `declare_queue`.

---
