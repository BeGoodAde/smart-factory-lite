# Smart Factory Lite - Technical Documentation

## 📋 Table of Contents

- [Architecture Overview](#architecture-overview)
- [Component Specifications](#component-specifications)
- [Protocol Documentation](#protocol-documentation)
- [API Reference](#api-reference)
- [Configuration Guide](#configuration-guide)
- [Deployment Guide](#deployment-guide)
- [Troubleshooting](#troubleshooting)

## Architecture Overview

### System Architecture

Smart Factory Lite follows a layered IoT architecture pattern:

```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌───────────────┐│
│  │   Web Dashboard │  │   Mobile Apps   │  │  Third-party  ││
│  │                 │  │                 │  │  Integration  ││
│  └─────────────────┘  └─────────────────┘  └───────────────┘│
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│                    MCP Server Layer                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌───────────────┐│
│  │   FastAPI       │  │   AI Analytics  │  │   Device      ││
│  │   REST APIs     │  │   Engine        │  │   Management  ││
│  └─────────────────┘  └─────────────────┘  └───────────────┘│
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│                    Edge Gateway Layer                       │
│  ┌─────────────────┐  ┌─────────────────┐  ┌───────────────┐│
│  │   MQTT Client   │  │   Data Buffer   │  │   Alert       ││
│  │                 │  │   & Processing  │  │   Processing  ││
│  └─────────────────┘  └─────────────────┘  └───────────────┘│
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│                    Device Layer                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌───────────────┐│
│  │   PLC Simulator │  │   MQTT Broker   │  │   Physical    ││
│  │   (Modbus TCP)  │  │   (Mosquitto)   │  │   Devices     ││
│  └─────────────────┘  └─────────────────┘  └───────────────┘│
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Device Layer**: PLC simulators generate realistic sensor data
2. **Edge Gateway**: Collects, processes, and forwards data via MQTT
3. **MCP Server**: Receives data, performs AI analysis, stores results
4. **Application Layer**: Provides APIs and interfaces for monitoring

## Component Specifications

### Phase 1: PLC Simulator

**File**: `phase-1-plc/modbus_plc_simulator.py`

#### Features
- **Modbus TCP Server**: Industrial protocol implementation
- **Real-time Simulation**: Temperature, pressure, flow rate sensors
- **Register Management**: Holding and input registers
- **Fault Injection**: Simulate equipment failures
- **Cross-compatibility**: pymodbus 2.x and 3.x support

#### Register Map

| Address | Type | Description | Range | Units |
|---------|------|-------------|--------|-------|
| 0 | Holding | Temperature | 0-100 | °C |
| 1 | Holding | Pressure | 0-100 | Bar |
| 2 | Holding | Flow Rate | 0-1000 | L/min |
| 3 | Holding | Vibration | 0-100 | Hz |
| 4 | Holding | Status Flags | 0-65535 | Bitfield |
| 10 | Input | Equipment Status | 0-7 | Enum |
| 11 | Input | Alarm Status | 0-255 | Bitfield |

#### Configuration

```python
class PLCConfig:
    host: str = "0.0.0.0"
    port: int = 502
    update_interval: float = 1.0
    temperature_range: Tuple[float, float] = (20.0, 80.0)
    pressure_range: Tuple[float, float] = (0.5, 5.0)
    flow_rate_range: Tuple[float, float] = (50.0, 500.0)
    fault_probability: float = 0.01
```

### Phase 2: Edge Gateway

**File**: `phase-2-edge/edge_gateway.py`

#### Features
- **MQTT Integration**: Publish/subscribe to topics
- **Data Buffering**: Store data during network outages
- **Alert Processing**: Real-time anomaly detection
- **Configuration Management**: YAML-based setup
- **Robust Connectivity**: Auto-reconnection logic

#### MQTT Topics

| Topic | Direction | QoS | Description |
|-------|-----------|-----|-------------|
| `smart_factory/device/{id}/data` | Publish | 1 | Sensor data |
| `smart_factory/device/{id}/alerts` | Publish | 2 | Alert messages |
| `smart_factory/device/{id}/commands` | Subscribe | 1 | Device commands |
| `smart_factory/system/status` | Publish | 0 | System status |

#### Message Format

```json
{
    "device_id": "plc_001",
    "timestamp": 1640995200.123,
    "data": {
        "temperature": 25.5,
        "pressure": 1.2,
        "flow_rate": 150.0,
        "vibration": 0.5
    },
    "status": "normal",
    "quality": "good"
}
```

### Phase 3: MCP Server

**File**: `phase-3-mcp/mcp_server.py`

#### Features
- **FastAPI Framework**: High-performance REST APIs
- **AI Analytics**: Machine learning algorithms
- **Device Management**: Centralized control
- **Real-time Processing**: WebSocket support
- **Database Integration**: Time-series data storage

#### AI Analytics Modules

1. **Anomaly Detection**
   - Statistical outlier detection
   - Time-series analysis
   - Pattern recognition

2. **Predictive Maintenance**
   - Equipment failure prediction
   - Maintenance scheduling
   - Cost optimization

3. **Trend Analysis**
   - Performance trending
   - Efficiency analysis
   - Capacity planning

## Protocol Documentation

### Modbus TCP

#### Connection Parameters
- **Port**: 502 (default)
- **Protocol**: TCP/IP
- **Encoding**: Big-endian (Modbus standard)
- **Timeout**: 5 seconds
- **Max Connections**: 100 concurrent

#### Function Codes Supported
- **01 (0x01)**: Read Coils
- **02 (0x02)**: Read Discrete Inputs
- **03 (0x03)**: Read Holding Registers
- **04 (0x04)**: Read Input Registers
- **05 (0x05)**: Write Single Coil
- **06 (0x06)**: Write Single Register
- **15 (0x0F)**: Write Multiple Coils
- **16 (0x10)**: Write Multiple Registers

### MQTT

#### Connection Parameters
- **Broker**: Eclipse Mosquitto
- **Port**: 1883 (non-TLS), 8883 (TLS)
- **Protocol Version**: 3.1.1
- **Keep Alive**: 60 seconds
- **Clean Session**: True

#### Quality of Service Levels
- **QoS 0**: At most once delivery (fire and forget)
- **QoS 1**: At least once delivery (acknowledged)
- **QoS 2**: Exactly once delivery (assured)

## API Reference

### Health Endpoints

#### GET /health
Returns service health status.

**Response**:
```json
{
    "status": "healthy",
    "timestamp": "2024-01-15T10:30:00Z",
    "version": "1.0.0",
    "services": {
        "database": "connected",
        "mqtt": "connected",
        "ai_engine": "ready"
    }
}
```

### Device Management

#### GET /devices
List all registered devices.

**Response**:
```json
{
    "devices": [
        {
            "device_id": "plc_001",
            "device_type": "plc",
            "location": "production_line_1",
            "status": "online",
            "last_seen": "2024-01-15T10:29:45Z"
        }
    ],
    "total": 1
}
```

#### POST /devices
Register a new device.

**Request**:
```json
{
    "device_id": "sensor_001",
    "device_type": "temperature_sensor",
    "location": "zone_a",
    "configuration": {
        "sample_rate": 1000,
        "thresholds": {
            "temperature": {"min": 0, "max": 100}
        }
    }
}
```

### Data Ingestion

#### POST /data
Submit sensor data for processing.

**Request**:
```json
{
    "device_id": "sensor_001",
    "timestamp": 1640995200.123,
    "data": {
        "temperature": 25.5,
        "humidity": 60.2
    }
}
```

### AI Analytics

#### POST /analysis
Request AI analysis on historical data.

**Request**:
```json
{
    "device_id": "sensor_001",
    "analysis_type": "anomaly_detection",
    "time_range": {
        "start": "2024-01-15T00:00:00Z",
        "end": "2024-01-15T23:59:59Z"
    },
    "parameters": {
        "sensitivity": 0.95,
        "algorithm": "isolation_forest"
    }
}
```

**Response**:
```json
{
    "analysis_id": "analysis_12345",
    "device_id": "sensor_001",
    "analysis_type": "anomaly_detection",
    "results": {
        "anomalies_detected": 3,
        "anomaly_score": 0.85,
        "recommendations": [
            "Check sensor calibration",
            "Inspect equipment for wear"
        ]
    },
    "timestamp": "2024-01-15T10:30:00Z"
}
```

## Configuration Guide

### Docker Environment Variables

Create a `.env` file for Docker Compose:

```env
# PLC Configuration
PLC_HOST=plc-simulator
PLC_PORT=502
PLC_UPDATE_INTERVAL=1.0

# MQTT Configuration
MQTT_BROKER=mosquitto
MQTT_PORT=1883
MQTT_USERNAME=
MQTT_PASSWORD=
MQTT_TLS_ENABLED=false

# MCP Server Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4
LOG_LEVEL=INFO

# Database Configuration (if using external DB)
DATABASE_URL=postgresql://user:pass@localhost:5432/smartfactory
REDIS_URL=redis://localhost:6379/0

# AI Configuration
AI_MODEL_PATH=/app/models
AI_BATCH_SIZE=100
AI_PREDICTION_INTERVAL=300
```

### Edge Gateway Configuration

Edit `phase-2-edge/edge_config.yaml`:

```yaml
# Edge Gateway Configuration
gateway:
  id: "edge_gateway_001"
  location: "factory_floor_1"
  
plc:
  host: "localhost"
  port: 502
  poll_interval: 1.0
  connection_timeout: 5.0
  retry_attempts: 3
  
mqtt:
  broker: "localhost"
  port: 1883
  username: ""
  password: ""
  keepalive: 60
  qos: 1
  retain: false
  
data_processing:
  buffer_size: 1000
  batch_interval: 10.0
  aggregation_window: 60.0
  
alerts:
  enabled: true
  thresholds:
    temperature:
      min: 0
      max: 100
    pressure:
      min: 0
      max: 10
  
logging:
  level: "INFO"
  file: "edge_gateway.log"
  max_size: "10MB"
  backup_count: 5
```

## Deployment Guide

### Docker Compose Deployment

1. **Prepare Environment**
   ```bash
   # Create network
   docker network create smart_factory_network
   
   # Create volumes
   docker volume create mosquitto_data
   docker volume create mosquitto_logs
   ```

2. **Start Services**
   ```bash
   # Start infrastructure services first
   docker-compose up -d mosquitto
   
   # Wait for MQTT broker
   sleep 10
   
   # Start application services
   docker-compose up -d plc-simulator edge-gateway mcp-server
   ```

3. **Verify Deployment**
   ```bash
   # Check service status
   docker-compose ps
   
   # Check logs
   docker-compose logs -f mcp-server
   
   # Test API
   curl http://localhost:8000/health
   ```

### Production Deployment Considerations

1. **Security**
   - Enable TLS for MQTT (port 8883)
   - Use HTTPS for API endpoints
   - Implement authentication and authorization
   - Configure firewall rules

2. **Monitoring**
   - Deploy Prometheus for metrics collection
   - Use Grafana for visualization
   - Set up alerting rules
   - Monitor container health

3. **Backup & Recovery**
   - Backup configuration files
   - Database backup strategy
   - Container image versioning
   - Disaster recovery procedures

4. **Scaling**
   - Horizontal scaling for edge gateways
   - Load balancing for API servers
   - Database read replicas
   - Message broker clustering

## Troubleshooting

### Common Issues

#### 1. Modbus Connection Failed

**Symptoms**: Cannot connect to PLC simulator
**Causes**: 
- Port 502 already in use
- Firewall blocking connection
- PLC simulator not running

**Solutions**:
```bash
# Check port usage
netstat -an | grep :502

# Kill processes using port
sudo lsof -ti:502 | xargs kill -9

# Start PLC simulator
python phase-1-plc/modbus_plc_simulator.py
```

#### 2. MQTT Connection Issues

**Symptoms**: Edge gateway cannot connect to MQTT broker
**Causes**:
- MQTT broker not running
- Network connectivity issues
- Incorrect credentials

**Solutions**:
```bash
# Start MQTT broker
docker run -it -p 1883:1883 eclipse-mosquitto

# Test MQTT connection
mosquitto_pub -h localhost -t test -m "hello"
mosquitto_sub -h localhost -t test

# Check broker logs
docker-compose logs mosquitto
```

#### 3. API Server Not Responding

**Symptoms**: HTTP requests to MCP server fail
**Causes**:
- Server not started
- Port 8000 in use
- Configuration errors

**Solutions**:
```bash
# Check server process
ps aux | grep mcp_server

# Check port usage
netstat -an | grep :8000

# Start server manually
cd phase-3-mcp
python mcp_server.py

# Check server logs
tail -f mcp_server.log
```

#### 4. Docker Container Issues

**Symptoms**: Containers failing to start or crashing
**Causes**:
- Resource constraints
- Configuration errors
- Image build issues

**Solutions**:
```bash
# Check container status
docker-compose ps

# View container logs
docker-compose logs [service_name]

# Rebuild containers
docker-compose build --no-cache

# Check resource usage
docker stats

# Remove and recreate containers
docker-compose down
docker-compose up --build
```

### Debugging Tools

#### 1. Modbus Testing
```bash
# Install modbus testing tools
pip install pymodbus[repl]

# Test Modbus connection
pymodbus.console tcp --host localhost --port 502
```

#### 2. MQTT Testing
```bash
# Install MQTT client tools
sudo apt-get install mosquitto-clients

# Subscribe to all topics
mosquitto_sub -h localhost -t "#" -v

# Publish test message
mosquitto_pub -h localhost -t "smart_factory/test" -m "test message"
```

#### 3. API Testing
```bash
# Install HTTP testing tools
pip install httpie

# Test API endpoints
http GET localhost:8000/health
http GET localhost:8000/devices
http POST localhost:8000/data device_id=test_001
```

### Performance Optimization

#### 1. Database Optimization
- Use connection pooling
- Implement proper indexing
- Optimize query patterns
- Consider time-series databases

#### 2. MQTT Optimization
- Use appropriate QoS levels
- Implement message batching
- Configure broker persistence
- Monitor message queue depths

#### 3. Container Optimization
- Use multi-stage builds
- Minimize image sizes
- Configure resource limits
- Use appropriate restart policies

---

For additional support, please refer to the main README or submit an issue on GitHub.
