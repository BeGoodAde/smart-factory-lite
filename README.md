# Smart Factory Lite: Zero to Hero IoT Automation Project

[![CI/CD](https://github.com/BeGoodAde/smart-factory-lite/actions/workflows/ci.yml/badge.svg)](https://github.com/BeGoodAde/smart-factory-lite/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Industrial IoT](https://img.shields.io/badge/IoT-Industrial-orange.svg)](https://github.com/BeGoodAde/smart-factory-lite)

##  Project Overview

This project takes you from foundational concepts to advanced cloud integration in developing an embedded smart automation application. You'll build an end-to-end industrial monitoring and control system that demonstrates real-world IoT, edge computing, and AI integration patterns.

** Star this repository if you find it helpful!**

##  Project Goals

Build a complete smart automation solution that:

- ✅ Simulates an industrial PLC providing machine data via Modbus TCP
- ✅ Uses Python-based edge devices for data collection and MQTT publishing
- ✅ Implements an MCP (Model Context Protocol) server for AI integration
- ✅ Integrates with cloud platforms for data visualization and storage
- ✅ Controls microcontrollers (ESP32) via MQTT commands
- ✅ Uses YAML for declarative device configuration
- ✅ Explores advanced IoT protocols (BLE, Zigbee)

##  Technologies Covered

### Hardware & Embedded
- **Microcontrollers**: ESP32
- **Single-Board Computers**: Raspberry Pi/Edge Device
- **Sensors**: Temperature, Status monitoring

### Programming Languages
- **Python**: Edge computing, MCP servers, data processing
- **C++**: ESP32 firmware development
- **YAML**: Declarative configuration (ESPHome)

### Protocols & Communication
- **Modbus TCP**: Industrial communication
- **MQTT**: IoT messaging
- **Bluetooth Low Energy (BLE)**: Wireless sensor networks
- **Zigbee**: Mesh networking
- **HTTP/REST**: Web APIs and cloud integration

### Cloud & Infrastructure
- **Azure IoT Hub / AWS IoT Core**: Cloud IoT platforms
- **InfluxDB**: Time-series database
- **Grafana**: Data visualization
- **Docker**: Containerization

##  Project Structure

```
smart-factory-lite/
├── docs/                           # Documentation and guides
│   ├── phase-1-plc-simulation.md
│   ├── phase-2-edge-device.md
│   ├── phase-3-mcp-server.md
│   ├── phase-4-cloud-integration.md
│   ├── phase-5-microcontroller.md
│   ├── phase-6-advanced-protocols.md
│   └── phase-7-enterprise.md
├── phase-1-plc/                    # PLC simulation setup
│   ├── modbus-config/
│   └── test-scripts/
├── phase-2-edge/                   # Edge device applications
│   ├── edge_gateway.py
│   ├── requirements.txt
│   └── config/
├── phase-3-mcp/                    # MCP server implementation
│   ├── mcp_contextualizer.py
│   ├── requirements.txt
│   └── config/
├── phase-4-cloud/                  # Cloud integration
│   ├── mqtt_to_influxdb.py
│   ├── grafana-dashboards/
│   ├── azure-iot/
│   └── docker/
├── phase-5-microcontroller/        # ESP32 firmware
│   ├── esphome/
│   │   └── pump_controller.yaml
│   ├── esp-idf/
│   │   └── main/
│   └── libraries/
├── phase-6-advanced/               # Advanced IoT protocols
│   ├── ble/
│   │   ├── peripheral/
│   │   └── central/
│   ├── zigbee/
│   │   └── zigbee2mqtt-config/
│   └── integration/
├── phase-7-enterprise/             # CI/CD and security
│   ├── ci-cd/
│   │   ├── .github/
│   │   └── docker/
│   ├── security/
│   └── deployment/
├── tools/                          # Utility scripts and tools
│   ├── mqtt-client-tools/
│   ├── modbus-test-tools/
│   └── monitoring/
└── docker-compose.yml              # Complete stack deployment
```

##  Quick Start

### Prerequisites

- **Development Environment**: VS Code with extensions
- **Hardware**: ESP32 development board, Raspberry Pi (optional)
- **Software**: Python 3.8+, Docker, Node.js
- **Cloud Account**: Azure or AWS (for cloud phases)

### Phase-by-Phase Implementation

1. **[Phase 1: PLC Simulation](docs/phase-1-plc-simulation.md)** - Set up Modbus TCP server
2. **[Phase 2: Edge Device](docs/phase-2-edge-device.md)** - Python MQTT gateway
3. **[Phase 3: MCP Server](docs/phase-3-mcp-server.md)** - AI context integration
4. **[Phase 4: Cloud Integration](docs/phase-4-cloud-integration.md)** - Data visualization
5. **[Phase 5: Microcontroller](docs/phase-5-microcontroller.md)** - ESP32 control
6. **[Phase 6: Advanced Protocols](docs/phase-6-advanced-protocols.md)** - BLE/Zigbee
7. **[Phase 7: Enterprise](docs/phase-7-enterprise.md)** - CI/CD and security

### One-Command Setup (Docker)

```bash
# Clone and start the complete stack
docker-compose up -d
```

##  Learning Path

### Beginner (Phases 1-3)
- Industrial communication protocols
- Edge computing concepts
- MQTT messaging patterns
- Basic Python programming for IoT

### Intermediate (Phases 4-5)
- Cloud IoT platforms
- Time-series databases
- Microcontroller programming
- YAML configuration management

### Advanced (Phases 6-7)
- Advanced IoT protocols (BLE, Zigbee)
- CI/CD for embedded systems
- IoT security best practices
- Enterprise deployment patterns

##  Tools and Software Setup

### Development Tools
```bash
# Install VS Code extensions
code --install-extension ms-python.python
code --install-extension ms-vscode.cpptools
code --install-extension esphome.esphome-vscode
code --install-extension ms-azuretools.vscode-azureiot

# Install Python dependencies
pip install -r requirements.txt
```

### Hardware Setup
- ESP32 development board with USB cable
- Breadboard and LEDs for testing
- Optional: Raspberry Pi for edge computing
- Optional: BLE/Zigbee sensors

##  Project Milestones

- [ ] **Phase 1**: Modbus TCP simulation running
- [ ] **Phase 2**: Edge device publishing to MQTT
- [ ] **Phase 3**: MCP server contextualizing data
- [ ] **Phase 4**: Cloud dashboard showing real-time data
- [ ] **Phase 5**: ESP32 responding to MQTT commands
- [ ] **Phase 6**: BLE or Zigbee sensors integrated
- [ ] **Phase 7**: Full CI/CD pipeline deployed

##  Contributing

This is an educational project. Feel free to:
- Report issues or bugs
- Suggest improvements
- Share your implementations
- Add new phases or protocols

##  License

This project is open source and available under the [MIT License](LICENSE).

##  Support

- **Documentation**: Check the `docs/` folder for detailed guides
- **Issues**: Use GitHub issues for bugs and questions
- **Discussions**: Join our community discussions

---

**Ready to become an IoT Hero?** Start with [Phase 1: PLC Simulation](docs/phase-1-plc-simulation.md)!
