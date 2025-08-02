# Smart Factory Lite - Complete Setup Guide

##  Quick Start - Complete System Setup

This guide will help you set up the entire Smart Factory Lite system from zero to hero!

##  System Requirements

### Software Prerequisites
- **Python 3.8+** - Programming language runtime
- **Git** - Version control (optional, for cloning)
- **VS Code** - Recommended IDE with extensions
- **Docker Desktop** - For containerized services (optional)

### Hardware (Optional)
- **ESP32 Development Board** - For microcontroller phases
- **Raspberry Pi** - For edge computing (can use your PC instead)
- **Breadboard & LEDs** - For testing hardware control

##  Installation Steps

### Step 1: Environment Setup

```powershell
# Create project directory
mkdir smart-factory-lite
cd smart-factory-lite

# Create Python virtual environment
python -m venv venv
venv\Scripts\activate

# Install base requirements
pip install pymodbus paho-mqtt flask pyyaml requests influxdb-client
```

### Step 2: Install MQTT Broker (Mosquitto)

**Option A: Windows Native Install**
1. Download from https://mosquitto.org/download/
2. Install and start service:
```cmd
net start mosquitto
```

**Option B: Docker (Recommended)**
```powershell
docker run -d --name mosquitto -p 1883:1883 -p 9001:9001 eclipse-mosquitto
```

### Step 3: Verify Installation

Create a quick test script:

```python
# test_setup.py
import sys

def test_imports():
    try:
        import pymodbus
        print(" pymodbus imported successfully")
    except ImportError:
        print(" pymodbus not found")
        
    try:
        import paho.mqtt.client as mqtt
        print(" paho-mqtt imported successfully")
    except ImportError:
        print(" paho-mqtt not found")
        
    try:
        import flask
        print(" flask imported successfully")
    except ImportError:
        print(" flask not found")
        
    try:
        import yaml
        print(" pyyaml imported successfully")
    except ImportError:
        print(" pyyaml not found")

def test_mqtt_broker():
    try:
        import paho.mqtt.client as mqtt
        client = mqtt.Client()
        result = client.connect("127.0.0.1", 1883, 60)
        if result == 0:
            print(" MQTT broker connection successful")
            client.disconnect()
        else:
            print(" MQTT broker connection failed")
    except Exception as e:
        print(f" MQTT broker test error: {e}")

if __name__ == "__main__":
    print("Smart Factory Lite - Setup Test")
    print("=" * 40)
    
    print("\nTesting Python packages:")
    test_imports()
    
    print("\nTesting MQTT broker:")
    test_mqtt_broker()
    
    print("\nIf all tests pass, you're ready to start!")
```

Run the test:
```powershell
python test_setup.py
```

##  Running the Complete System

### Terminal 1: PLC Simulator
```powershell
cd phase-1-plc
python modbus_plc_simulator.py
```

### Terminal 2: Edge Gateway  
```powershell
cd phase-2-edge
python edge_gateway.py
```

### Terminal 3: MCP Server
```powershell
cd phase-3-mcp
python mcp_contextualizer.py
```

### Terminal 4: Testing & Monitoring
```powershell
# Test MQTT messages
cd phase-2-edge
python mqtt_test_client.py

# Test MCP API
cd phase-3-mcp
python test_mcp_client.py
```

## 🌐 Web Interfaces

Once everything is running:

- **MCP Server API**: http://localhost:5000/mcp/status
- **Current Data**: http://localhost:5000/mcp/current  
- **Insights**: http://localhost:5000/mcp/insights
- **Historical Data**: http://localhost:5000/mcp/history

##  Expected Data Flow

```
PLC Simulator (Port 502) 
    ↓ [Modbus TCP]
Edge Gateway (MQTT Publisher)
    ↓ [MQTT Messages]
MQTT Broker (Port 1883)
    ↓ [Subscription]
MCP Server (Port 5000)
    ↓ [REST API]
AI/Visualization Tools
```

## Troubleshooting Common Issues

### Issue: "Port already in use"
```powershell
# Check what's using the port
netstat -an | findstr :502
netstat -an | findstr :1883
netstat -an | findstr :5000

# Kill process if needed
taskkill /F /PID <process_id>
```

### Issue: "Module not found"
```powershell
# Reinstall requirements
pip install --force-reinstall pymodbus paho-mqtt flask pyyaml
```

### Issue: "MQTT connection failed"
```powershell
# Test MQTT broker
mosquitto_pub -h localhost -t test -m "hello"
mosquitto_sub -h localhost -t test
```

### Issue: "No data in MCP server"
1. Check if PLC simulator is running
2. Verify Edge Gateway is connected to both Modbus and MQTT
3. Check MQTT topic names match between components

##  Monitoring Commands

### Check MQTT Traffic
```powershell
# Subscribe to all factory topics
mosquitto_sub -h localhost -t "factory/+/+"

# Publish test command
mosquitto_pub -h localhost -t "factory/pump/command" -m '{"type":"get_status"}'
```

### Check Modbus Connection
```powershell
cd phase-1-plc
python test_modbus_client.py
```

### Check System Status
```powershell
# Test all MCP endpoints
curl http://localhost:5000/mcp/status
curl http://localhost:5000/mcp/current
curl http://localhost:5000/mcp/insights
```

##  Success Criteria

Your system is working correctly when:

1. ✅ PLC Simulator shows changing values
2. ✅ Edge Gateway logs "Data: Status=X, Temp=Y°C"  
3. ✅ MCP Server shows "Updated data" messages
4. ✅ API endpoints return JSON data
5. ✅ MQTT messages visible in test client

##  Getting Help

### Debugging Steps
1. **Check logs** - Each component shows detailed logging
2. **Test connections** - Use the provided test scripts
3. **Verify configuration** - Check YAML files and IP addresses
4. **Restart components** - Sometimes a clean restart helps

### Log Levels
To get more detailed logging, modify the logging level in each component:
```python
logging.basicConfig(level=logging.DEBUG)  # Change INFO to DEBUG
```

##  Next Steps

Once your basic system is running:

1. **Explore the APIs** - Try different MCP endpoints
2. **Modify thresholds** - Change temperature alerts in MCP server
3. **Add custom logic** - Extend the contextualization rules
4. **Prepare for Phase 4** - Cloud integration and visualization

##  Advanced Setup (Optional)

### Docker Compose Setup
For a complete containerized setup, you can use Docker Compose (requires Docker Desktop):

```yaml
# docker-compose.yml
version: '3.8'
services:
  mosquitto:
    image: eclipse-mosquitto
    ports:
      - "1883:1883"
      - "9001:9001"
    
  influxdb:
    image: influxdb:2.0
    ports:
      - "8086:8086"
    environment:
      - INFLUXDB_DB=factory_data
      
  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

Start with:
```powershell
docker-compose up -d
```

This completes your foundational setup! You now have a working smart factory simulation with PLC data, edge processing, and AI-ready contextualization.

---

** Congratulations!** You've successfully set up the foundation of your Smart Factory Lite system. You're now ready to explore cloud integration, visualization, and advanced IoT protocols!
