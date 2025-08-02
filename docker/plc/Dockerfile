# Dockerfile for PLC Simulator
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY phase-1-plc/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy PLC simulator code
COPY phase-1-plc/ /app/

# Create logs directory
RUN mkdir -p /app/logs

# Expose Modbus TCP port
EXPOSE 502

# Set environment variables
ENV PYTHONPATH=/app
ENV MODBUS_HOST=0.0.0.0
ENV MODBUS_PORT=502

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import socket; s=socket.socket(); s.connect(('localhost', 502)); s.close()" || exit 1

# Run PLC simulator
CMD ["python", "modbus_plc_simulator.py"]
