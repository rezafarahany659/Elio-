FROM python:3.12-slim

# SDDesk needs nothing beyond the Python standard library.
WORKDIR /app

# Hosted platforms inject PORT; HOST must be 0.0.0.0 or the container is
# unreachable from outside.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8765 \
    SDDESK_DATA_DIR=/data \
    SDDESK_LOG_DIR=/logs

COPY . .

RUN mkdir -p /data /logs

EXPOSE 8765

# The database is created on first start, so an empty volume is fine.
CMD ["python", "app.py"]
