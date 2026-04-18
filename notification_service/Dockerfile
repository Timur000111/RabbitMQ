FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared_contracts ./shared_contracts
COPY notification_service ./notification_service

ENV PYTHONPATH=/app

EXPOSE 8002

CMD ["uvicorn", "notification_service.app.main:app", "--host", "0.0.0.0", "--port", "8002"]
