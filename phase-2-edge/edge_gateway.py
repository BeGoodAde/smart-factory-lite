# edge_gateway.py
import yaml
import json
import time
import logging
import threading
from datetime import datetime
from typing import Dict, Any, Optional

try:
    # Try newer pymodbus version (3.x+)
    from pymodbus.client import ModbusTcpClient
except ImportError:
    # Fallback to older pymodbus version (2.x)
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
