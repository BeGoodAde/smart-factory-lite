# Smart Factory Lite - Edge Gateway Dockerfile
# MQTT Edge Gateway Container

FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY phase-2-edge/requirements.txt /app/requirements.txt
COPY requirements.txt /app/requirements-base.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -r requirements-base.txt

# Copy edge gateway code
COPY phase-2-edge/ /app/

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash edge_user && \
    chown -R edge_user:edge_user /app
USER edge_user

# Environment variables
ENV PYTHONPATH=/app
ENV PLC_HOST=localhost
ENV PLC_PORT=502
ENV MQTT_BROKER=localhost
ENV MQTT_PORT=1883
ENV POLL_INTERVAL=5
ENV LOG_LEVEL=INFO

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD ps aux | grep '[e]dge_gateway.py' || exit 1

# Default command
CMD ["python", "edge_gateway.py", "--plc-host", "${PLC_HOST}", "--mqtt-broker", "${MQTT_BROKER}"]