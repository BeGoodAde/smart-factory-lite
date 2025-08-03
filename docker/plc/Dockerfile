# Smart Factory Lite - PLC Simulator Dockerfile
# Modbus TCP PLC Simulator Container

FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY phase-1-plc/requirements.txt /app/requirements.txt
COPY requirements.txt /app/requirements-base.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -r requirements-base.txt

# Copy PLC simulator code
COPY phase-1-plc/ /app/

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash plc_user && \
    chown -R plc_user:plc_user /app
USER plc_user

# Expose Modbus TCP port
EXPOSE 502

# Environment variables
ENV PYTHONPATH=/app
ENV PLC_HOST=0.0.0.0
ENV PLC_PORT=502
ENV LOG_LEVEL=INFO

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import socket; s=socket.socket(); s.settimeout(5); s.connect(('localhost', 502)); s.close()" || exit 1

# Default command
CMD ["python", "modbus_plc_simulator.py"]