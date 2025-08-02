#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 2: Edge Gateway
MQTT Data Collection and Processing Gateway

This module collects data from the PLC via Modbus and publishes it to MQTT broker.
It acts as an edge computing device for IoT data processing.
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional
import yaml
from pymodbus.client.sync import ModbusTcpClient
from paho.mqtt.client import Client as MqttClient
import threading

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EdgeGateway:
    """Smart Factory Edge Gateway for IoT Data Processing"""
    
    def __init__(self, config_path: str = "config/edge_config.yaml"):
        self.config = self._load_config(config_path)
        self.plc_client = None
        self.mqtt_client = None
        self.running = False
        
        # Data processing
        self.data_buffer = []
        self.last_readings = {}
        
        # Connection status
        self.plc_connected = False
        self.mqtt_connected = False
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as file:
                config = yaml.safe_load(file)
                logger.info(f"✅ Configuration loaded from {config_path}")
                return config
        except FileNotFoundError:
            logger.warning(f"⚠️ Config file {config_path} not found, using defaults")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"❌ Error loading config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'plc': {
                'host': 'localhost',
                'port': 502,
                'timeout': 5,
                'retry_interval': 10
            },
            'mqtt': {
                'broker': 'localhost',
                'port': 1883,
                'keepalive': 60,
                'topics': {
                    'data': 'factory/pump/data',
                    'status': 'factory/pump/status',
                    'commands': 'factory/pump/command'
                }
            },
            'data_collection': {
                'interval': 5,
                'batch_size': 10,
                'enable_filtering': True,
                'change_threshold': 0.1
            },
            'registers': {
                'holding': {
                    'pump_1_status': 0,
                    'pump_1_speed': 1,
                    'pump_2_status': 2,
                    'pump_2_speed': 3,
                    'system_mode': 4
                },
                'input': {
                    'pump_1_temp': 10,
                    'pump_1_pressure': 11,
                    'pump_2_temp': 12,
                    'pump_2_pressure': 13,
                    'system_temp': 14,
                    'flow_rate': 15,
                    'power_consumption': 16,
                    'alarm_status': 17
                }
            }
        }
    
    def _setup_plc_connection(self) -> bool:
        """Setup PLC connection"""
        try:
            plc_config = self.config['plc']
            self.plc_client = ModbusTcpClient(
                host=plc_config['host'],
                port=plc_config['port'],
                timeout=plc_config['timeout']
            )
            
            if self.plc_client.connect():
                self.plc_connected = True
                logger.info(f"✅ Connected to PLC at {plc_config['host']}:{plc_config['port']}")
                return True
            else:
                logger.error("❌ Failed to connect to PLC")
                return False
                
        except Exception as e:
            logger.error(f"❌ PLC connection error: {e}")
            return False
    
    def _setup_mqtt_connection(self) -> bool:
        """Setup MQTT connection"""
        try:
            mqtt_config = self.config['mqtt']
            self.mqtt_client = MqttClient()
            
            # Set callbacks
            self.mqtt_client.on_connect = self._on_mqtt_connect
            self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
            self.mqtt_client.on_message = self._on_mqtt_message
            
            # Connect to broker
            self.mqtt_client.connect(
                mqtt_config['broker'],
                mqtt_config['port'],
                mqtt_config['keepalive']
            )
            
            # Start MQTT loop in background
            self.mqtt_client.loop_start()
            
            # Subscribe to command topics
            command_topic = mqtt_config['topics']['commands']
            self.mqtt_client.subscribe(command_topic)
            logger.info(f"📡 Subscribed to MQTT topic: {command_topic}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ MQTT connection error: {e}")
            return False
    
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            self.mqtt_connected = True
            logger.info("✅ Connected to MQTT broker")
        else:
            logger.error(f"❌ MQTT connection failed with code {rc}")
    
    def _on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT disconnect callback"""
        self.mqtt_connected = False
        logger.warning("⚠️ Disconnected from MQTT broker")
    
    def _on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages"""
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode())
            logger.info(f"📨 Received MQTT message on {topic}: {payload}")
            
            # Process commands
            if 'factory/pump/command' in topic:
                self._process_command(payload)
                
        except Exception as e:
            logger.error(f"❌ Error processing MQTT message: {e}")
    
    def _process_command(self, command: Dict[str, Any]):
        """Process incoming commands"""
        try:
            cmd_type = command.get('type')
            device = command.get('device', 'pump_1')
            value = command.get('value', 0)
            
            register_map = self.config['registers']['holding']
            
            if cmd_type == 'start_pump':
                status_register = register_map.get(f'{device}_status')
                speed_register = register_map.get(f'{device}_speed')
                
                if status_register is not None and speed_register is not None:
                    # Turn on pump
                    self.plc_client.write_register(status_register, 1)
                    self.plc_client.write_register(speed_register, value)
                    logger.info(f"✅ Started {device} at {value}% speed")
                    
            elif cmd_type == 'stop_pump':
                status_register = register_map.get(f'{device}_status')
                if status_register is not None:
                    self.plc_client.write_register(status_register, 0)
                    logger.info(f"🛑 Stopped {device}")
                    
            elif cmd_type == 'set_speed':
                speed_register = register_map.get(f'{device}_speed')
                if speed_register is not None:
                    self.plc_client.write_register(speed_register, value)
                    logger.info(f"⚙️ Set {device} speed to {value}%")
            
            # Send status update
            self._publish_status_update()
            
        except Exception as e:
            logger.error(f"❌ Error processing command: {e}")
    
    def _read_plc_data(self) -> Optional[Dict[str, Any]]:
        """Read data from PLC"""
        if not self.plc_connected:
            return None
        
        try:
            data = {
                'timestamp': datetime.utcnow().isoformat(),
                'device_id': 'edge_gateway_001',
                'data': {}
            }
            
            # Read holding registers
            holding_regs = self.config['registers']['holding']
            for name, address in holding_regs.items():
                result = self.plc_client.read_holding_registers(address, 1)
                if not result.isError():
                    data['data'][name] = result.registers[0]
            
            # Read input registers
            input_regs = self.config['registers']['input']
            for name, address in input_regs.items():
                result = self.plc_client.read_input_registers(address, 1)
                if not result.isError():
                    # Apply scaling for certain sensors
                    value = result.registers[0]
                    if 'temp' in name:
                        value = value / 10.0  # Temperature scaling
                    elif 'pressure' in name:
                        value = value / 100.0  # Pressure scaling
                    elif 'flow_rate' in name:
                        value = value / 10.0  # Flow rate scaling
                    
                    data['data'][name] = value
            
            return data
            
        except Exception as e:
            logger.error(f"❌ Error reading PLC data: {e}")
            return None
    
    def _process_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process and filter data"""
        if not self.config['data_collection']['enable_filtering']:
            return raw_data
        
        processed_data = raw_data.copy()
        threshold = self.config['data_collection']['change_threshold']
        
        # Change detection filtering
        if self.last_readings:
            significant_changes = {}
            for key, value in raw_data['data'].items():
                if key in self.last_readings:
                    last_value = self.last_readings[key]
                    if isinstance(value, (int, float)) and isinstance(last_value, (int, float)):
                        change_percent = abs(value - last_value) / (last_value + 0.001)  # Avoid division by zero
                        if change_percent > threshold:
                            significant_changes[key] = {
                                'current': value,
                                'previous': last_value,
                                'change_percent': change_percent
                            }
            
            if significant_changes:
                processed_data['significant_changes'] = significant_changes
        
        # Update last readings
        self.last_readings = raw_data['data'].copy()
        
        # Add computed metrics
        data = processed_data['data']
        processed_data['computed'] = {
            'total_power': data.get('power_consumption', 0),
            'system_efficiency': self._calculate_efficiency(data),
            'alarm_count': bin(data.get('alarm_status', 0)).count('1'),
            'pumps_running': sum([
                data.get('pump_1_status', 0),
                data.get('pump_2_status', 0)
            ])
        }
        
        return processed_data
    
    def _calculate_efficiency(self, data: Dict[str, Any]) -> float:
        """Calculate system efficiency"""
        try:
            flow_rate = data.get('flow_rate', 0)
            power_consumption = data.get('power_consumption', 1)
            
            # Simple efficiency calculation: flow per unit power
            efficiency = flow_rate / power_consumption if power_consumption > 0 else 0
            return round(efficiency, 3)
        except:
            return 0.0
    
    def _publish_data(self, data: Dict[str, Any]):
        """Publish data to MQTT"""
        if not self.mqtt_connected:
            return
        
        try:
            topic = self.config['mqtt']['topics']['data']
            payload = json.dumps(data, indent=2)
            
            self.mqtt_client.publish(topic, payload)
            logger.info(f"📤 Published data to {topic}")
            
        except Exception as e:
            logger.error(f"❌ Error publishing data: {e}")
    
    def _publish_status_update(self):
        """Publish gateway status"""
        if not self.mqtt_connected:
            return
        
        try:
            status = {
                'timestamp': datetime.utcnow().isoformat(),
                'gateway_id': 'edge_gateway_001',
                'status': 'online',
                'connections': {
                    'plc': self.plc_connected,
                    'mqtt': self.mqtt_connected
                },
                'uptime': time.time() - self.start_time if hasattr(self, 'start_time') else 0
            }
            
            topic = self.config['mqtt']['topics']['status']
            payload = json.dumps(status)
            self.mqtt_client.publish(topic, payload)
            
        except Exception as e:
            logger.error(f"❌ Error publishing status: {e}")
    
    async def _data_collection_loop(self):
        """Main data collection loop"""
        interval = self.config['data_collection']['interval']
        
        while self.running:
            try:
                # Read data from PLC
                raw_data = self._read_plc_data()
                
                if raw_data:
                    # Process data
                    processed_data = self._process_data(raw_data)
                    
                    # Add to buffer
                    self.data_buffer.append(processed_data)
                    
                    # Publish data
                    self._publish_data(processed_data)
                    
                    # Batch processing
                    batch_size = self.config['data_collection']['batch_size']
                    if len(self.data_buffer) >= batch_size:
                        logger.info(f"📊 Processed batch of {len(self.data_buffer)} readings")
                        self.data_buffer.clear()
                
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"❌ Error in data collection loop: {e}")
                await asyncio.sleep(interval)
    
    async def start(self):
        """Start the edge gateway"""
        logger.info("🌐 Starting Smart Factory Edge Gateway...")
        self.start_time = time.time()
        
        # Setup connections
        if not self._setup_plc_connection():
            logger.error("❌ Cannot start without PLC connection")
            return False
        
        if not self._setup_mqtt_connection():
            logger.error("❌ Cannot start without MQTT connection")
            return False
        
        self.running = True
        
        # Publish initial status
        self._publish_status_update()
        
        logger.info("✅ Edge Gateway started successfully!")
        logger.info("📊 Data Collection Configuration:")
        logger.info(f"   - Collection Interval: {self.config['data_collection']['interval']} seconds")
        logger.info(f"   - Batch Size: {self.config['data_collection']['batch_size']}")
        logger.info(f"   - Filtering Enabled: {self.config['data_collection']['enable_filtering']}")
        
        # Start data collection loop
        await self._data_collection_loop()
    
    def stop(self):
        """Stop the edge gateway"""
        logger.info("🛑 Stopping Edge Gateway...")
        self.running = False
        
        if self.plc_client:
            self.plc_client.close()
        
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        
        logger.info("✅ Edge Gateway stopped")

def main():
    """Main entry point"""
    print("🌐 Smart Factory Lite - Edge Gateway")
    print("=" * 50)
    
    gateway = EdgeGateway()
    
    try:
        asyncio.run(gateway.start())
    except KeyboardInterrupt:
        print("\n🛑 Edge Gateway stopped by user")
        gateway.stop()
    except Exception as e:
        print(f"❌ Error: {e}")
        gateway.stop()

if __name__ == "__main__":
    main()
