# Smart Factory Lite IoT Automation Platform

[![CI/CD](https://github.com/BeGoodAde/Smart-Factory-Lite/actions/workflows/ci.yml/badge.svg)](https://github.com/BeGoodAde/Smart-Factory-Lite/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Industrial IoT](https://img.shields.io/badge/IoT-Industrial-orange.svg)](https://github.com/BeGoodAde/Smart-Factory-Lite)
[![Docker](https://img.shields.io/badge/Docker-Supported-blue.svg)](https://docker.com)

## 🏭 Complete IoT Automation Platform

**Smart Factory Lite** is a comprehensive Industrial IoT automation platform that demonstrates real-world industrial protocols, edge computing, and AI integration. Built for learning, prototyping, and production deployment of smart manufacturing systems.

![Smart Factory Architecture](docs/architecture-diagram.png)

## ✨ Key Features

### 🔧 Industrial Protocol Support
- **Modbus TCP** - PLC communication and industrial device control
- **MQTT** - IoT messaging and real-time data streaming  
- **REST APIs** - Modern web service integration
- **WebSocket** - Real-time dashboard updates

### 🤖 AI Integration
- **MCP Server** - Model Context Protocol for AI integration
- **Predictive Analytics** - Machine learning for equipment maintenance
- **Anomaly Detection** - Real-time monitoring and alerts
- **Data Analytics** - Historical data analysis and insights

### 🐳 Production Ready
- **Docker Orchestration** - Complete containerized deployment
- **CI/CD Pipeline** - Automated testing and deployment
- **Scalable Architecture** - Microservices design pattern
- **Professional Documentation** - Complete setup and API guides

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Docker & Docker Compose
- Git

### 1. Clone Repository
```bash
git clone https://github.com/BeGoodAde/Smart-Factory-Lite.git
cd Smart-Factory-Lite
```

### 2. Docker Deployment (Recommended)
```bash
# Start complete platform
docker-compose up --build

# Access services
# - MCP Server: http://localhost:8000
# - MQTT Broker: localhost:1883
# - PLC Simulator: localhost:502
```

### 3. Manual Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Start services individually
python phase-1-plc/modbus_plc_simulator.py    # Terminal 1
python phase-2-edge/edge_gateway.py           # Terminal 2  
python phase-3-mcp/mcp_server.py              # Terminal 3
```

## 🏗️ Platform Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PLC Simulator │────│  Edge Gateway   │────│   MCP Server    │
│   (Modbus TCP)  │    │   (MQTT/HTTP)   │    │  (AI/Analytics) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
    ┌────▼────┐             ┌────▼────┐             ┌────▼────┐
    │Industrial│             │   IoT   │             │   AI    │
    │ Devices │             │Messaging│             │Services │
    └─────────┘             └─────────┘             └─────────┘
```

### Components

| Component | Purpose | Technology | Port |
|-----------|---------|------------|------|
| **PLC Simulator** | Industrial device simulation | Modbus TCP | 502 |
| **Edge Gateway** | Data collection & processing | MQTT, Python | - |
| **MCP Server** | AI integration & analytics | FastAPI, REST | 8000 |
| **MQTT Broker** | IoT messaging backbone | Mosquitto | 1883 |

## 📊 Platform Capabilities

### Industrial Automation
- ✅ Real-time PLC data collection
- ✅ Equipment status monitoring  
- ✅ Process control and automation
- ✅ Historical data logging

### IoT Integration  
- ✅ MQTT publish/subscribe messaging
- ✅ Edge computing and data processing
- ✅ Device management and monitoring
- ✅ Scalable microservices architecture

### AI & Analytics
- ✅ Predictive maintenance algorithms
- ✅ Anomaly detection and alerting
- ✅ Performance optimization insights
- ✅ Custom AI model integration

## 🔧 Development

### Project Structure
```
Smart-Factory-Lite/
├── phase-1-plc/          # PLC Simulator (Modbus TCP)
├── phase-2-edge/         # Edge Gateway (MQTT)
├── phase-3-mcp/          # MCP Server (AI Integration)
├── docker/               # Docker configurations
├── docs/                 # Documentation
├── .github/workflows/    # CI/CD pipeline
└── requirements.txt      # Python dependencies
```

### Running Tests
```bash
# Run comprehensive test suite
python comprehensive_test.py

# Run component tests
pytest phase-1-plc/
pytest phase-2-edge/
pytest phase-3-mcp/
```

### API Documentation
- **MCP Server API**: http://localhost:8000/docs
- **Health Checks**: http://localhost:8000/health
- **Swagger UI**: http://localhost:8000/redoc

## 📚 Documentation

- [📋 Project Overview](PROJECT_OVERVIEW.md)
- [⚙️ Setup Guide](SETUP.md)  
- [🔧 Development Notes](DEVELOPMENT_NOTES.md)
- [🤝 Contributing](CONTRIBUTING.md)
- [📖 Phase 1: PLC Simulation](docs/phase-1-plc-simulation.md)
- [📖 Phase 2: Edge Device](docs/phase-2-edge-device.md)
- [📖 Phase 3: MCP Server](docs/phase-3-mcp-server.md)

## 🌟 Use Cases

### Industrial IoT
- Manufacturing process monitoring
- Equipment predictive maintenance
- Energy management systems
- Quality control automation

### Education & Training
- Industrial protocol learning
- IoT architecture demonstration
- AI integration examples
- Professional development

### Prototyping & Development
- Smart factory proof-of-concepts
- Industrial IoT solutions
- Edge computing applications
- AI-powered analytics

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Development Setup
```bash
# Clone and setup development environment
git clone https://github.com/BeGoodAde/Smart-Factory-Lite.git
cd Smart-Factory-Lite

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install development dependencies
pip install -r requirements.txt
```

## 📄 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

## 🚀 Deployment

### Production Deployment
```bash
# Production Docker deployment
docker-compose -f docker-compose.prod.yml up -d

# Scale services
docker-compose up --scale edge-gateway=3
```

### Cloud Deployment
- AWS IoT Core integration
- Azure IoT Hub compatibility
- Google Cloud IoT support
- Kubernetes deployment ready

## 📧 Support

- **Issues**: [GitHub Issues](https://github.com/BeGoodAde/Smart-Factory-Lite/issues)
- **Discussions**: [GitHub Discussions](https://github.com/BeGoodAde/Smart-Factory-Lite/discussions)
- **Documentation**: [Project Wiki](https://github.com/BeGoodAde/Smart-Factory-Lite/wiki)

## ⭐ Star This Repository

If you find this project helpful, please give it a star! ⭐

---

**Smart Factory Lite** - Building the future of industrial automation, one protocol at a time. 🏭✨