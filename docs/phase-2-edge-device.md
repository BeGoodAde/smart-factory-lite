# Phase 2: The Edge Device - Python Modbus Client & MQTT Publisher

##  Objective

Create a Python application on an edge device (e.g., Raspberry Pi or your development machine) that acts as a Modbus TCP client to read data from the simulated PLC and then publishes this data to an MQTT broker.

##  Prerequisites

- Completed Phase 1 (PLC Simulator running)
- Python 3.8+ installed
- Network connectivity to your PLC simulator
- Basic understanding of MQTT messaging

##  Technologies Used

- **Edge Device**: Development machine, Raspberry Pi, or Linux VM
- **Language**: Python
- **Libraries**: pymodbus (Modbus client), paho-mqtt (MQTT client)
- **Protocols**: Modbus TCP, MQTT

##  Step-by-Step Instructions

### Step 1: Set up MQTT Broker

You have two options for the MQTT broker:

#### Option A: Local Mosquitto Broker (Recommended for beginners)

**On Windows:**
1. Download Mosquitto from [mosquitto.org](https://mosquitto.org/download/)
2. Install the Windows version
3. Open Command Prompt as Administrator
4. Start the service:
   ```cmd
   net start mosquitto
   ```

**Alternative - Docker approach:**
```bash
docker run -it -p 1883:1883 -p 9001:9001 eclipse-mosquitto
```

#### Option B: Azure IoT Hub (For cloud integration)

1. Create an Azure IoT Hub in Azure Portal
2. Register a device and get connection string
3. Use MQTT over TLS (port 8883)

### Step 2: Install Python Dependencies

Create a virtual environment and install required packages:

```bash
cd phase-2-edge

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure the Edge Gateway Application

Create configuration file for easy management:

```yaml
# config/edge_config.yaml
modbus:
  host: "127.0.0.1"
  port: 502
  slave_id: 1
  registers:
    pump_status:
      address: 0
      type: "holding"
    pump_temperature:
      address: 1
      type: "holding"
      scale: 0.1  # Divide by 10 to get actual temperature

mqtt:
  broker_host: "127.0.0.1"
  broker_port: 1883
  username: null  # Set if your broker requires authentication
  password: null
  topics:
    data: "factory/pump/data"
    command: "factory/pump/command"
    status: "factory/pump/status"
  client_id: "edge_gateway_001"

edge:
  device_id: "edge_gateway_001"
  location: "factory_floor"
  read_interval: 5  # seconds
  reconnect_delay: 10  # seconds
  max_retries: 3

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### Step 4: Create the Edge Gateway Application

```python
# edge_gateway.py
import yaml
import json
import time
import logging
import threading
from datetime import datetime
from typing import Dict, Any, Optional
from pymodbus.client.tcp import ModbusTcpClient
import paho.mqtt.client as mqtt
from dataclasses import dataclass

@dataclass
class ModbusRegister:
    address: int
    type: str
    scale: float = 1.0
    name: str = ""

class EdgeGateway:
    def __init__(self, config_path: str = "config/edge_config.yaml"):
        """Initialize the Edge Gateway with configuration"""
        self.config = self._load_config(config_path)
        self.setup_logging()
        
        # Initialize clients
        self.modbus_client = None
        self.mqtt_client = None
        
        # State management
        self.running = False
        self.connected_to_plc = False
        self.connected_to_mqtt = False
        self.last_data = {}
        
        # Thread management
        self.data_thread = None
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            # Return default config if file not found
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'modbus': {
                'host': '127.0.0.1',
                'port': 502,
                'slave_id': 1,
                'registers': {
                    'pump_status': {'address': 0, 'type': 'holding'},
                    'pump_temperature': {'address': 1, 'type': 'holding', 'scale': 0.1}
                }
            },
            'mqtt': {
                'broker_host': '127.0.0.1',
                'broker_port': 1883,
                'topics': {
                    'data': 'factory/pump/data',
                    'command': 'factory/pump/command',
                    'status': 'factory/pump/status'
                },
                'client_id': 'edge_gateway_001'
            },
            'edge': {
                'device_id': 'edge_gateway_001',
                'location': 'factory_floor',
                'read_interval': 5,
                'reconnect_delay': 10,
                'max_retries': 3
            },
            'logging': {
                'level': 'INFO'
            }
        }
    
    def setup_logging(self):
        """Configure logging"""
        log_level = self.config['logging'].get('level', 'INFO')
        log_format = self.config['logging'].get('format', 
                                               '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        logging.basicConfig(
            level=getattr(logging, log_level),
            format=log_format
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_modbus_client(self):
        """Initialize Modbus TCP client"""
        modbus_config = self.config['modbus']
        
        self.modbus_client = ModbusTcpClient(
            host=modbus_config['host'],
            port=modbus_config['port']
        )
        
        self.logger.info(f"Modbus client configured for {modbus_config['host']}:{modbus_config['port']}")
    
    def setup_mqtt_client(self):
        """Initialize MQTT client"""
        mqtt_config = self.config['mqtt']
        
        self.mqtt_client = mqtt.Client(client_id=mqtt_config['client_id'])
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
        self.mqtt_client.on_message = self._on_mqtt_message
        
        # Set credentials if provided
        username = mqtt_config.get('username')
        password = mqtt_config.get('password')
        if username and password:
            self.mqtt_client.username_pw_set(username, password)
        
        self.logger.info(f"MQTT client configured for {mqtt_config['broker_host']}:{mqtt_config['broker_port']}")
    
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            self.connected_to_mqtt = True
            self.logger.info("Connected to MQTT broker successfully!")
            
            # Subscribe to command topic
            command_topic = self.config['mqtt']['topics']['command']
            client.subscribe(command_topic)
            self.logger.info(f"Subscribed to command topic: {command_topic}")
            
            # Publish initial status
            self._publish_status("online")
        else:
            self.connected_to_mqtt = False
            self.logger.error(f"Failed to connect to MQTT broker, return code {rc}")
    
    def _on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        self.connected_to_mqtt = False
        self.logger.warning("Disconnected from MQTT broker")
    
    def _on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages"""
        try:
            topic = msg.topic
            payload = msg.payload.decode()
            self.logger.info(f"Received MQTT message on {topic}: {payload}")
            
            # Parse command (basic implementation)
            if topic == self.config['mqtt']['topics']['command']:
                self._handle_command(payload)
                
        except Exception as e:
            self.logger.error(f"Error processing MQTT message: {e}")
    
    def _handle_command(self, payload: str):
        """Handle incoming commands"""
        try:
            command = json.loads(payload)
            cmd_type = command.get('type')
            
            self.logger.info(f"Processing command: {cmd_type}")
            
            if cmd_type == 'get_status':
                self._publish_status("online" if self.running else "offline")
            elif cmd_type == 'get_data':
                if self.last_data:
                    self._publish_data(self.last_data)
            else:
                self.logger.warning(f"Unknown command type: {cmd_type}")
                
        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON in command: {payload}")
        except Exception as e:
            self.logger.error(f"Error handling command: {e}")
    
    def connect_modbus(self) -> bool:
        """Connect to Modbus server"""
        try:
            if self.modbus_client.connect():
                self.connected_to_plc = True
                self.logger.info("Connected to Modbus PLC successfully!")
                return True
            else:
                self.connected_to_plc = False
                self.logger.error("Failed to connect to Modbus PLC")
                return False
        except Exception as e:
            self.connected_to_plc = False
            self.logger.error(f"Modbus connection error: {e}")
            return False
    
    def connect_mqtt(self) -> bool:
        """Connect to MQTT broker"""
        try:
            mqtt_config = self.config['mqtt']
            self.mqtt_client.connect(
                mqtt_config['broker_host'],
                mqtt_config['broker_port'],
                60  # keepalive
            )
            
            # Start MQTT loop in background
            self.mqtt_client.loop_start()
            
            # Wait a moment for connection
            time.sleep(1)
            return self.connected_to_mqtt
            
        except Exception as e:
            self.logger.error(f"MQTT connection error: {e}")
            return False
    
    def read_modbus_data(self) -> Optional[Dict[str, Any]]:
        """Read data from Modbus registers"""
        if not self.connected_to_plc:
            return None
        
        try:
            registers_config = self.config['modbus']['registers']
            slave_id = self.config['modbus']['slave_id']
            data = {}
            
            # Read all configured registers
            for name, reg_config in registers_config.items():
                address = reg_config['address']
                scale = reg_config.get('scale', 1.0)
                
                # Read holding register
                result = self.modbus_client.read_holding_registers(
                    address, 1, unit=slave_id
                )
                
                if not result.isError():
                    raw_value = result.registers[0]
                    scaled_value = raw_value * scale
                    data[name] = scaled_value
                else:
                    self.logger.error(f"Error reading register {name} at address {address}")
                    return None
            
            # Add metadata
            data.update({
                'timestamp': time.time(),
                'timestamp_iso': datetime.utcnow().isoformat() + 'Z',
                'device_id': self.config['edge']['device_id'],
                'location': self.config['edge']['location']
            })
            
            return data
            
        except Exception as e:
            self.logger.error(f"Error reading Modbus data: {e}")
            return None
    
    def _publish_data(self, data: Dict[str, Any]):
        """Publish data to MQTT"""
        if not self.connected_to_mqtt:
            return
        
        try:
            topic = self.config['mqtt']['topics']['data']
            payload = json.dumps(data, default=str)
            
            result = self.mqtt_client.publish(topic, payload)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                self.logger.debug(f"Published data to {topic}")
            else:
                self.logger.error(f"Failed to publish data, error code: {result.rc}")
                
        except Exception as e:
            self.logger.error(f"Error publishing data: {e}")
    
    def _publish_status(self, status: str):
        """Publish device status"""
        if not self.connected_to_mqtt:
            return
        
        try:
            topic = self.config['mqtt']['topics']['status']
            status_data = {
                'device_id': self.config['edge']['device_id'],
                'status': status,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'modbus_connected': self.connected_to_plc,
                'mqtt_connected': self.connected_to_mqtt
            }
            
            payload = json.dumps(status_data)
            self.mqtt_client.publish(topic, payload)
            
        except Exception as e:
            self.logger.error(f"Error publishing status: {e}")
    
    def data_collection_loop(self):
        """Main data collection loop"""
        self.logger.info("Starting data collection loop")
        read_interval = self.config['edge']['read_interval']
        
        while self.running:
            try:
                # Read data from PLC
                data = self.read_modbus_data()
                
                if data:
                    self.last_data = data
                    self._publish_data(data)
                    
                    # Log summary
                    pump_status = data.get('pump_status', 'Unknown')
                    pump_temp = data.get('pump_temperature', 'Unknown')
                    self.logger.info(f"Data: Status={pump_status}, Temp={pump_temp}°C")
                else:
                    self.logger.warning("Failed to read Modbus data")
                    
                    # Attempt to reconnect if disconnected
                    if not self.connected_to_plc:
                        self.logger.info("Attempting to reconnect to Modbus...")
                        self.connect_modbus()
                
                time.sleep(read_interval)
                
            except Exception as e:
                self.logger.error(f"Error in data collection loop: {e}")
                time.sleep(read_interval)
    
    def start(self):
        """Start the edge gateway"""
        self.logger.info("Starting Edge Gateway...")
        
        # Setup clients
        self.setup_modbus_client()
        self.setup_mqtt_client()
        
        # Connect to services
        if not self.connect_modbus():
            self.logger.error("Failed to connect to Modbus - continuing anyway")
        
        if not self.connect_mqtt():
            self.logger.error("Failed to connect to MQTT - exiting")
            return False
        
        # Start data collection
        self.running = True
        self.data_thread = threading.Thread(target=self.data_collection_loop)
        self.data_thread.daemon = True
        self.data_thread.start()
        
        self.logger.info("Edge Gateway started successfully!")
        return True
    
    def stop(self):
        """Stop the edge gateway"""
        self.logger.info("Stopping Edge Gateway...")
        
        self.running = False
        
        # Publish offline status
        self._publish_status("offline")
        
        # Disconnect clients
        if self.modbus_client:
            self.modbus_client.close()
        
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        
        self.logger.info("Edge Gateway stopped")

def main():
    """Main entry point"""
    import sys
    
    # Create edge gateway
    gateway = EdgeGateway()
    
    try:
        if gateway.start():
            print("\n" + "="*60)
            print("EDGE GATEWAY RUNNING")
            print("="*60)
            print(f"Device ID: {gateway.config['edge']['device_id']}")
            print(f"Modbus PLC: {gateway.config['modbus']['host']}:{gateway.config['modbus']['port']}")
            print(f"MQTT Broker: {gateway.config['mqtt']['broker_host']}:{gateway.config['mqtt']['broker_port']}")
            print(f"Data Topic: {gateway.config['mqtt']['topics']['data']}")
            print(f"Command Topic: {gateway.config['mqtt']['topics']['command']}")
            print("\nPress Ctrl+C to stop...")
            print("="*60)
            
            # Keep main thread alive
            while True:
                time.sleep(1)
        else:
            print("Failed to start Edge Gateway")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nShutting down Edge Gateway...")
        gateway.stop()
        sys.exit(0)

if __name__ == "__main__":
    main()
```

### Step 5: Create Configuration and Support Files

Create the config directory and files:

```bash
mkdir config
```

### Step 6: Test MQTT Communication

Create a simple MQTT test tool:

```python
# mqtt_test_client.py
import paho.mqtt.client as mqtt
import json
import time
from datetime import datetime

class MQTTTestClient:
    def __init__(self, broker_host="127.0.0.1", broker_port=1883):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.client = mqtt.Client("mqtt_test_client")
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print(f"✅ Connected to MQTT broker at {self.broker_host}:{self.broker_port}")
            # Subscribe to all factory topics
            client.subscribe("factory/+/+")
            print("📡 Subscribed to factory/+/+")
        else:
            print(f"❌ Failed to connect, return code {rc}")
    
    def on_message(self, client, userdata, msg):
        try:
            topic = msg.topic
            payload = msg.payload.decode()
            
            print(f"\n📨 Message received:")
            print(f"   Topic: {topic}")
            
            # Try to parse as JSON for better formatting
            try:
                data = json.loads(payload)
                print(f"   Data: {json.dumps(data, indent=2)}")
            except:
                print(f"   Payload: {payload}")
                
        except Exception as e:
            print(f"❌ Error processing message: {e}")
    
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client.connect(self.broker_host, self.broker_port, 60)
            self.client.loop_start()
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def send_command(self, command_type="get_status"):
        """Send a test command"""
        command = {
            "type": command_type,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }
        
        topic = "factory/pump/command"
        payload = json.dumps(command)
        
        result = self.client.publish(topic, payload)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"📤 Sent command '{command_type}' to {topic}")
        else:
            print(f"❌ Failed to send command, error code: {result.rc}")
    
    def disconnect(self):
        """Disconnect from broker"""
        self.client.loop_stop()
        self.client.disconnect()

def main():
    print("MQTT Test Client")
    print("================")
    
    client = MQTTTestClient()
    
    if client.connect():
        try:
            print("\nListening for messages... (Press Ctrl+C to stop)")
            print("Commands:")
            print("  's' - Send status command")
            print("  'd' - Send data command")
            print("  'q' - Quit")
            
            while True:
                cmd = input("\nEnter command: ").strip().lower()
                
                if cmd == 'q':
                    break
                elif cmd == 's':
                    client.send_command("get_status")
                elif cmd == 'd':
                    client.send_command("get_data")
                else:
                    print("Unknown command")
                    
        except KeyboardInterrupt:
            print("\nExiting...")
        finally:
            client.disconnect()
    else:
        print("Failed to connect to MQTT broker")

if __name__ == "__main__":
    main()
```

### Step 7: Running and Testing

1. **Start your PLC simulator** (from Phase 1):
   ```bash
   cd phase-1-plc
   python modbus_plc_simulator.py
   ```

2. **Start your MQTT broker** (if using local Mosquitto)

3. **Run the edge gateway**:
   ```bash
   cd phase-2-edge
   python edge_gateway.py
   ```

4. **Test with MQTT client**:
   ```bash
   python mqtt_test_client.py
   ```

## 🎓 Learning Outcomes

After completing Phase 2, you will understand:

✅ **Edge Computing**: Role of edge devices in IoT architectures  
✅ **MQTT Protocol**: Publish/subscribe messaging patterns  
✅ **Data Translation**: Converting Modbus data to MQTT messages  
✅ **Configuration Management**: Using YAML for application configuration  
✅ **Error Handling**: Robust connection management and reconnection logic  
✅ **Threading**: Background data collection and MQTT communication

## 🔧 Troubleshooting

### Common Issues:

1. **ModuleNotFoundError**
   ```bash
   pip install -r requirements.txt
   ```

2. **MQTT Connection Failed**
   - Check if Mosquitto is running
   - Verify firewall settings
   - Test with: `mosquitto_pub -h localhost -t test -m "hello"`

3. **Modbus Connection Failed**
   - Ensure PLC simulator is running
   - Check IP address and port configuration
   - Verify no firewall blocking

4. **No Data Received**
   - Check MQTT topic subscriptions
   - Verify data publishing with: `mosquitto_sub -h localhost -t "factory/+/+"`

## 📊 Expected Output

When running successfully, you should see:

```
Edge Gateway: Connected to MQTT Broker!
Edge Gateway: Connected to Modbus PLC successfully!
Data: Status=1, Temp=27.3°C
Published to MQTT topic: factory/pump/data
```

## ➡️ Next Steps

With your edge gateway publishing real-time data to MQTT, proceed to **[Phase 3: MCP Server](../docs/phase-3-mcp-server.md)** to add AI context and intelligence to your data stream.

---

**🎉 Success!** Your edge device is now bridging industrial protocols (Modbus) with modern IoT messaging (MQTT). You've created the foundation for real-time data streaming in your smart factory!
