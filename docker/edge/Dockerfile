# Dockerfile for Edge Gateway
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY phase-2-edge/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy edge gateway code
COPY phase-2-edge/ /app/

# Create logs and config directories
RUN mkdir -p /app/logs /app/config

# Set environment variables
ENV PYTHONPATH=/app
ENV PLC_HOST=localhost
ENV PLC_PORT=502
ENV MQTT_BROKER=localhost
ENV MQTT_PORT=1883

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8001/health', timeout=5)" || exit 1

# Run edge gateway
CMD ["python", "edge_gateway.py"]
