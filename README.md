# Smart Factory Lite IoT Automation Platform

[![CI/CD](https://github.com/BeGoodAde/Smart-Factory-Lite/actions/workflows/ci.yml/badge.svg)](https://github.com/BeGoodAde/Smart-Factory-Lite/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Industrial IoT](https://img.shields.io/badge/IoT-Industrial-orange.svg)](https://github.com/BeGoodAde/Smart-Factory-Lite)
[![Docker](https://img.shields.io/badge/Docker-Enabled-blue.svg)](https://www.docker.com/)

## 🏭 Complete IoT Automation Platform

**Smart Factory Lite** is a professional-grade IoT automation platform that demonstrates modern industrial protocols, edge computing, and AI integration. This project showcases a complete end-to-end solution for industrial automation and monitoring.

### ⭐ **Star this repository if you find it helpful!**

## 🎯 Platform Overview

Build a complete smart automation solution featuring:

- 🔧 **PLC Simulation** - Industrial control with Modbus TCP protocol
- 🌐 **Edge Gateway** - MQTT-based data collection and processing
- 🤖 **AI Integration** - MCP server with machine learning capabilities
- ☁️ **Cloud Connectivity** - Real-time data visualization and storage
- 🐳 **Containerization** - Complete Docker orchestration
- 📊 **Analytics Dashboard** - Professional monitoring interface

## 🛠 Technologies & Protocols

### Industrial Protocols
- **Modbus TCP** - PLC communication and control
- **MQTT** - IoT messaging and telemetry
- **HTTP/REST** - Web APIs and cloud integration
- **WebSocket** - Real-time data streaming

### Programming Languages
- **Python 3.8+** - Core platform development
- **JavaScript** - Web dashboard interfaces
- **YAML** - Configuration management
- **SQL** - Data persistence and analytics

### Infrastructure & DevOps
- **Docker & Docker Compose** - Containerization
- **GitHub Actions** - CI/CD pipeline
- **Pytest** - Comprehensive testing
- **FastAPI** - High-performance web APIs

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Docker and Docker Compose
- Git

### 1. Clone Repository
```bash
git clone https://github.com/BeGoodAde/Smart-Factory-Lite.git
cd Smart-Factory-Lite
```

### 2. Install Dependencies
```bash
# Install all dependencies
pip install -r requirements.txt

# Or install by component
pip install -r phase-1-plc/requirements.txt
pip install -r phase-2-edge/requirements.txt
pip install -r phase-3-mcp/requirements.txt
```

### 3. Start with Docker (Recommended)
```bash
# Start complete platform
docker-compose up --build

# Or start individual services
docker-compose up mosquitto plc-simulator
docker-compose up edge-gateway mcp-server
```

### 4. Manual Setup
```bash
# Terminal 1: Start PLC Simulator
cd phase-1-plc
python modbus_plc_simulator.py

# Terminal 2: Start Edge Gateway
cd phase-2-edge
python edge_gateway.py

# Terminal 3: Start MCP Server
cd phase-3-mcp
python mcp_server.py
```

## 📁 Project Structure

```
Smart-Factory-Lite/
├── phase-1-plc/           # PLC Simulation with Modbus TCP
│   ├── modbus_plc_simulator.py
│   ├── test_modbus_client.py
│   └── requirements.txt
├── phase-2-edge/          # Edge Gateway with MQTT
│   ├── edge_gateway.py
│   ├── config/edge_config.yaml
│   ├── mqtt_test_client.py
│   └── requirements.txt
├── phase-3-mcp/           # MCP Server with AI Integration
│   ├── mcp_server.py
│   └── requirements.txt
├── docker/                # Docker configurations
│   ├── plc/Dockerfile
│   ├── edge/Dockerfile
│   ├── mcp/Dockerfile
│   └── mosquitto/mosquitto.conf
├── .github/workflows/     # CI/CD pipeline
├── docs/                  # Detailed documentation
├── docker-compose.yml     # Complete orchestration
├── requirements.txt       # All dependencies
└── README.md             # This file
```

## 🌟 Key Features

### 🔧 PLC Simulation (Phase 1)
- **Modbus TCP Server** - Industrial protocol implementation
- **Register Management** - Holding registers for sensor data
- **Real-time Data** - Simulated pump status and temperature
- **Cross-compatible** - Works with pymodbus 2.x and 3.x

### 🌐 Edge Gateway (Phase 2)
- **MQTT Integration** - Publish sensor data to broker
- **Data Processing** - Real-time filtering and aggregation
- **Reconnection Logic** - Robust error handling
- **Configuration Management** - YAML-based setup

### 🤖 MCP Server (Phase 3)
- **AI Integration** - FastAPI-based REST APIs
- **Anomaly Detection** - Machine learning algorithms
- **Predictive Maintenance** - Failure prediction models
- **Device Management** - Centralized control interface

### 🐳 Docker Orchestration
- **Multi-service Setup** - Complete platform in containers
- **Service Discovery** - Automatic network configuration
- **Volume Management** - Persistent data storage
- **Health Monitoring** - Container health checks

## 📊 API Endpoints

### MCP Server (Port 8000)
```
GET  /                     # Service status
GET  /health              # Health check
GET  /devices             # List all devices
GET  /devices/{id}        # Get device details
POST /devices/{id}/data   # Receive device data
POST /analyze             # AI analysis
POST /command             # Send device commands
GET  /historical/{id}     # Historical data
```

### MQTT Topics
```
factory/pump/data         # Sensor data publishing
factory/pump/command      # Device commands
factory/pump/status       # Device status updates
```

## 🧪 Testing

```bash
# Run all tests
python -m pytest

# Test specific components
python comprehensive_test.py

# Test PLC connection
cd phase-1-plc && python test_modbus_client.py

# Test MQTT connection
cd phase-2-edge && python mqtt_test_client.py
```

## 📈 Monitoring & Analytics

### Built-in Dashboards
- **Device Status** - Real-time monitoring
- **Performance Metrics** - KPI tracking
- **Alert Management** - Automated notifications
- **Historical Trends** - Data visualization

### Integration Ready
- **InfluxDB** - Time series database
- **Grafana** - Advanced visualization
- **Prometheus** - Metrics collection
- **ELK Stack** - Log management

## 🔒 Security Features

- **Authentication** - API key management
- **Encryption** - TLS/SSL support
- **Access Control** - Role-based permissions
- **Audit Logging** - Security event tracking

## 📚 Documentation

- [📖 Setup Guide](SETUP.md) - Detailed installation
- [🏗 Project Overview](PROJECT_OVERVIEW.md) - Architecture details
- [🤝 Contributing](CONTRIBUTING.md) - Development guidelines
- [📝 Phase Documentation](docs/) - Component-specific guides

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🌟 Acknowledgments

- **Industrial IoT Community** - Best practices and protocols
- **Open Source Contributors** - Essential libraries and tools
- **Docker Team** - Containerization platform
- **FastAPI Team** - High-performance web framework

## 📞 Support

- 📧 **Issues**: [GitHub Issues](https://github.com/BeGoodAde/Smart-Factory-Lite/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/BeGoodAde/Smart-Factory-Lite/discussions)
- 📖 **Documentation**: [Project Wiki](https://github.com/BeGoodAde/Smart-Factory-Lite/wiki)

---

**Built with ❤️ for the Industrial IoT Community**

⭐ **Don't forget to star this repository if it helped you!** ⭐