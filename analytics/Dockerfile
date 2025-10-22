FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /analytics

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY analyse_flight_time.py dashboard_app.py ./


ENV ANALYTICS_LOG_PATH=/data/events.log
ENV POLL_SECONDS=0

EXPOSE 8501

CMD ["python", "/analytics/analyse_flight_time.py"]
