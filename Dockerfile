# Netrun: сборка и запуск FastAPI-бэкенда, который сам отдаёт фронтенд.
# Без этого Netrun определяет проект как статический сайт (из-за index.html
# в корне) и поднимает nginx, где /api/calculate отвечает 405.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# requirements.txt ссылается на backend/require.txt, поэтому копируем оба.
COPY requirements.txt .
COPY backend/require.txt backend/require.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

# Netrun передаёт порт в переменной PORT.
CMD ["sh", "-c", "uvicorn main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8080}"]
