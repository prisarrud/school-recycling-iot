FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY dashboard.py evaluate.py forecast.py simulator.py consumer.py telemetry.py ./
COPY db/telemetry.sql ./db/telemetry.sql
