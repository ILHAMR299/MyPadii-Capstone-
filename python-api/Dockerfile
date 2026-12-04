FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt
COPY config.py main.py ./
COPY bot ./bot
COPY services ./services
COPY python-api ./python-api

EXPOSE 8000
CMD ["uvicorn", "app:app", "--app-dir", "/app/python-api", "--host", "0.0.0.0", "--port", "8000"]
