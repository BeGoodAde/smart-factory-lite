# Smart Factory Lite - MCP Server Dockerfile
# AI-Integrated MCP Server Container

FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY phase-3-mcp/requirements.txt /app/requirements.txt
COPY requirements.txt /app/requirements-base.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -r requirements-base.txt

# Copy MCP server code
COPY phase-3-mcp/ /app/

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash mcp_user && \
    chown -R mcp_user:mcp_user /app
USER mcp_user

# Environment variables
ENV PYTHONPATH=/app
ENV API_HOST=0.0.0.0
ENV API_PORT=8000
ENV MQTT_BROKER=localhost
ENV MQTT_PORT=1883
ENV LOG_LEVEL=INFO
ENV WORKERS=1

# Expose API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["python", "-m", "uvicorn", "mcp_server:app", "--host", "0.0.0.0", "--port", "8000"]