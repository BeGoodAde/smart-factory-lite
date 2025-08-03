#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 2: Edge Gateway
MQTT Gateway for Industrial IoT Data Collection

This module acts as an edge gateway that:
1. Collects data from the Modbus PLC simulator
2. Processes and formats the data
3. Publishes data to MQTT broker
4. Provides local caching and buffering
"""

import asyncio
import json
import logging
import time
import signal
import sys
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import yaml

# MQTT Client
try:
    import paho.mqtt.client as mqtt
    from paho.mqtt.client import MQTTv311
    MQTT_AVAILABLE = True
except ImportError:
    print("Warning: paho-mqtt not available. Install with: pip install paho-mqtt")
    MQTT_AVAILABLE = False

# Modbus Client
try:
    from pymodbus.client import ModbusTcpClient
    PYMODBUS_V3 = True
except ImportError:
    try:
        from pymodbus.client.sync import ModbusTcpClient
        PYMODBUS_V3 = False
    except ImportError:
        print("Warning: pymodbus not available. Install with: pip install pymodbus>=2.5.3")
        ModbusTcpClient = None

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('edge_gateway.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class PLCData:
    """Data structure for PLC sensor readings"""
    timestamp: str
    pump_status: int
    pump_speed: int
    pump_temperature: float
    pump_pressure: float
    pump_flow_rate: float
    line_status: int
    production_count: int
    quality_score: float
    ambient_temperature: float
    humidity: float
    vibration_x: float
    vibration_y: float
    vibration_z: float
    system_status: int
    error_code: int
    uptime_hours: int
    energy_consumption: float

@dataclass
class EdgeGatewayConfig:
    """Configuration for Edge Gateway"""
    
    # PLC Configuration
    plc_host: str = "localhost"
    plc_port: int = 502
    plc_poll_interval: int = 5
    
    # MQTT Configuration
    mqtt_broker: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: Optional[str] = None
    mqtt_password: Optional[str] = None
    mqtt_client_id: str = "smart_factory_edge_gateway"
    mqtt_keepalive: int = 60
    
    # Topics
    mqtt_topic_data: str = "factory/pump/data"
    mqtt_topic_status: str = "factory/pump/status"
    mqtt_topic_command: str = "factory/pump/command"
    mqtt_topic_alerts: str = "factory/pump/alerts"
    
    # Data Processing
    data_buffer_size: int = 100
    enable_data_validation: bool = True
    enable_local_storage: bool = True
    
    # Quality of Service
    mqtt_qos: int = 1
    mqtt_retain: bool = False

class PLCRegisters:
    """PLC Register definitions - must match simulator"""
    
    PUMP_STATUS = 1
    PUMP_SPEED = 2
    PUMP_TEMPERATURE = 3
    PUMP_PRESSURE = 4
    PUMP_FLOW_RATE = 5
    
    LINE_STATUS = 11
    PRODUCTION_COUNT = 12
    PRODUCTION_COUNT_HIGH = 13
    QUALITY_SCORE = 14
    
    AMBIENT_TEMP = 21
    HUMIDITY = 22
    VIBRATION_X = 23
    VIBRATION_Y = 24
    VIBRATION_Z = 25
    
    SYSTEM_STATUS = 31
    ERROR_CODE = 32
    UPTIME = 33
    ENERGY_CONSUMPTION = 35

class SmartFactoryEdgeGateway:
    """Smart Factory Edge Gateway for IoT Data Collection"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config = self.load_config(config_file)
        self.running = False
        
        # Clients
        self.plc_client = None
        self.mqtt_client = None
        
        # Data management
        self.data_buffer: List[PLCData] = []
        self.last_data: Optional[PLCData] = None
        self.connection_status = {
            "plc_connected": False,
            "mqtt_connected": False,
            "last_plc_read": None,
            "last_mqtt_publish": None
        }
        
        # Statistics
        self.stats = {
            "data_points_collected": 0,
            "mqtt_messages_sent": 0,
            "plc_read_errors": 0,
            "mqtt_publish_errors": 0,
            "gateway_start_time": time.time()
        }
        
        logger.info("Smart Factory Edge Gateway initialized")
    
    def load_config(self, config_file: Optional[str]) -> EdgeGatewayConfig:
        """Load configuration from YAML file or use defaults"""
        
        if config_file:
            try:
                with open(config_file, 'r') as f:
                    config_data = yaml.safe_load(f)
                    logger.info(f"Configuration loaded from {config_file}")
                    return EdgeGatewayConfig(**config_data)
            except Exception as e:
                logger.error(f"Failed to load config from {config_file}: {e}")
                logger.info("Using default configuration")
        
        return EdgeGatewayConfig()
    
    def setup_plc_connection(self) -> bool:
        """Setup connection to PLC simulator"""
        
        if not ModbusTcpClient:
            logger.error("pymodbus not available - cannot connect to PLC")
            return False
        
        try:
            self.plc_client = ModbusTcpClient(self.config.plc_host, port=self.config.plc_port)
            
            if self.plc_client.connect():
                self.connection_status["plc_connected"] = True
                logger.info(f"Connected to PLC at {self.config.plc_host}:{self.config.plc_port}")
                return True
            else:
                logger.error(f"Failed to connect to PLC at {self.config.plc_host}:{self.config.plc_port}")
                return False
                
        except Exception as e:
            logger.error(f"PLC connection error: {e}")
            return False
    
    def setup_mqtt_connection(self) -> bool:
        """Setup connection to MQTT broker"""
        
        if not MQTT_AVAILABLE:
            logger.error("paho-mqtt not available - cannot connect to MQTT broker")
            return False
        
        try:
            self.mqtt_client = mqtt.Client(
                client_id=self.config.mqtt_client_id,
                protocol=MQTTv311,
                clean_session=True
            )
            
            # Set callbacks
            self.mqtt_client.on_connect = self.on_mqtt_connect
            self.mqtt_client.on_disconnect = self.on_mqtt_disconnect
            self.mqtt_client.on_message = self.on_mqtt_message
            self.mqtt_client.on_publish = self.on_mqtt_publish
            
            # Set credentials if provided
            if self.config.mqtt_username and self.config.mqtt_password:
                self.mqtt_client.username_pw_set(
                    self.config.mqtt_username,
                    self.config.mqtt_password
                )
            
            # Connect to broker
            self.mqtt_client.connect(
                self.config.mqtt_broker,
                self.config.mqtt_port,
                self.config.mqtt_keepalive
            )
            
            # Start MQTT loop in background
            self.mqtt_client.loop_start()
            
            logger.info(f"MQTT client configured for {self.config.mqtt_broker}:{self.config.mqtt_port}")
            return True
            
        except Exception as e:
            logger.error(f"MQTT connection error: {e}")
            return False
    
    def on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            self.connection_status["mqtt_connected"] = True
            logger.info("Connected to MQTT broker")
            
            # Subscribe to command topic
            client.subscribe(self.config.mqtt_topic_command, qos=self.config.mqtt_qos)
            logger.info(f"Subscribed to commands on {self.config.mqtt_topic_command}")
            
        else:
            logger.error(f"Failed to connect to MQTT broker: {rc}")
    
    def on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        self.connection_status["mqtt_connected"] = False
        logger.warning(f"Disconnected from MQTT broker: {rc}")
    
    def on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages (commands)"""
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode())
            
            logger.info(f"Received command on {topic}: {payload}")
            
            if topic == self.config.mqtt_topic_command:
                self.handle_command(payload)
                
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
    
    def on_mqtt_publish(self, client, userdata, mid):
        """MQTT publish callback"""
        self.stats["mqtt_messages_sent"] += 1
        self.connection_status["last_mqtt_publish"] = datetime.now(timezone.utc).isoformat()
    
    def handle_command(self, command: Dict[str, Any]):
        """Handle commands received via MQTT"""
        
        try:
            cmd_type = command.get("command")
            cmd_params = command.get("parameters", {})
            
            if cmd_type == "start_pump":
                self.send_plc_command(PLCRegisters.PUMP_STATUS, 1)
                logger.info("Pump start command executed")
                
            elif cmd_type == "stop_pump":
                self.send_plc_command(PLCRegisters.PUMP_STATUS, 0)
                logger.info("Pump stop command executed")
                
            elif cmd_type == "set_pump_speed":
                speed = cmd_params.get("speed", 0)
                self.send_plc_command(PLCRegisters.PUMP_SPEED, speed)
                logger.info(f"Pump speed set to {speed} RPM")
                
            else:
                logger.warning(f"Unknown command: {cmd_type}")
                
        except Exception as e:
            logger.error(f"Error handling command: {e}")
    
    def send_plc_command(self, register: int, value: int) -> bool:
        """Send command to PLC"""
        
        if not self.plc_client or not self.connection_status["plc_connected"]:
            logger.error("PLC not connected - cannot send command")
            return False
        
        try:
            result = self.plc_client.write_register(register - 1, value)
            
            if result.isError():
                logger.error(f"Error writing to register {register}: {result}")
                return False
            
            logger.info(f"Successfully wrote {value} to register {register}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending PLC command: {e}")
            return False
    
    def read_plc_data(self) -> Optional[PLCData]:
        """Read complete data set from PLC"""
        
        if not self.plc_client or not self.connection_status["plc_connected"]:
            return None
        
        try:
            # Read all required registers in one call for efficiency
            registers = self.plc_client.read_holding_registers(0, 40)
            
            if registers.isError():
                logger.error(f"Error reading PLC registers: {registers}")
                self.stats["plc_read_errors"] += 1
                return None
            
            values = registers.registers
            
            # Parse register values (adjust indices for 0-based array)
            production_count = (values[PLCRegisters.PRODUCTION_COUNT_HIGH - 1] << 16) + values[PLCRegisters.PRODUCTION_COUNT - 1]
            
            plc_data = PLCData(
                timestamp=datetime.now(timezone.utc).isoformat(),
                pump_status=values[PLCRegisters.PUMP_STATUS - 1],
                pump_speed=values[PLCRegisters.PUMP_SPEED - 1],
                pump_temperature=values[PLCRegisters.PUMP_TEMPERATURE - 1] / 10.0,
                pump_pressure=values[PLCRegisters.PUMP_PRESSURE - 1] / 100.0,
                pump_flow_rate=values[PLCRegisters.PUMP_FLOW_RATE - 1] / 10.0,
                line_status=values[PLCRegisters.LINE_STATUS - 1],
                production_count=production_count,
                quality_score=values[PLCRegisters.QUALITY_SCORE - 1] / 100.0,
                ambient_temperature=values[PLCRegisters.AMBIENT_TEMP - 1] / 10.0,
                humidity=values[PLCRegisters.HUMIDITY - 1] / 10.0,
                vibration_x=values[PLCRegisters.VIBRATION_X - 1] / 100.0,
                vibration_y=values[PLCRegisters.VIBRATION_Y - 1] / 100.0,
                vibration_z=values[PLCRegisters.VIBRATION_Z - 1] / 100.0,
                system_status=values[PLCRegisters.SYSTEM_STATUS - 1],
                error_code=values[PLCRegisters.ERROR_CODE - 1],
                uptime_hours=values[PLCRegisters.UPTIME - 1],
                energy_consumption=values[PLCRegisters.ENERGY_CONSUMPTION - 1] / 10.0
            )
            
            self.connection_status["last_plc_read"] = plc_data.timestamp
            self.stats["data_points_collected"] += 1
            
            return plc_data
            
        except Exception as e:
            logger.error(f"Error reading PLC data: {e}")
            self.stats["plc_read_errors"] += 1
            return None
    
    def validate_data(self, data: PLCData) -> bool:
        """Validate PLC data for reasonable ranges"""
        
        if not self.config.enable_data_validation:
            return True
        
        try:
            # Check for reasonable ranges
            if data.pump_temperature < -40 or data.pump_temperature > 200:
                logger.warning(f"Temperature out of range: {data.pump_temperature}°C")
                return False
            
            if data.pump_pressure < 0 or data.pump_pressure > 50:
                logger.warning(f"Pressure out of range: {data.pump_pressure} bar")
                return False
            
            if data.pump_speed < 0 or data.pump_speed > 5000:
                logger.warning(f"Speed out of range: {data.pump_speed} RPM")
                return False
            
            if data.humidity < 0 or data.humidity > 100:
                logger.warning(f"Humidity out of range: {data.humidity}%")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating data: {e}")
            return False
    
    def publish_data_to_mqtt(self, data: PLCData) -> bool:
        """Publish PLC data to MQTT broker"""
        
        if not self.mqtt_client or not self.connection_status["mqtt_connected"]:
            logger.warning("MQTT not connected - cannot publish data")
            return False
        
        try:
            # Convert to dictionary for JSON serialization
            data_dict = asdict(data)
            
            # Add metadata
            data_dict["gateway_id"] = self.config.mqtt_client_id
            data_dict["data_version"] = "1.0"
            
            # Publish main data
            payload = json.dumps(data_dict, indent=2)
            
            result = self.mqtt_client.publish(
                self.config.mqtt_topic_data,
                payload,
                qos=self.config.mqtt_qos,
                retain=self.config.mqtt_retain
            )
            
            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                logger.error(f"Failed to publish data: {result.rc}")
                self.stats["mqtt_publish_errors"] += 1
                return False
            
            # Publish status summary
            status_data = {
                "timestamp": data.timestamp,
                "pump_running": data.pump_status == 1,
                "line_running": data.line_status == 1,
                "has_errors": data.error_code != 0,
                "production_count": data.production_count,
                "energy_consumption": data.energy_consumption
            }
            
            status_payload = json.dumps(status_data)
            self.mqtt_client.publish(
                self.config.mqtt_topic_status,
                status_payload,
                qos=self.config.mqtt_qos,
                retain=True  # Retain status for new subscribers
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error publishing to MQTT: {e}")
            self.stats["mqtt_publish_errors"] += 1
            return False
    
    def buffer_data(self, data: PLCData):
        """Add data to local buffer"""
        
        self.data_buffer.append(data)
        
        # Maintain buffer size
        if len(self.data_buffer) > self.config.data_buffer_size:
            self.data_buffer.pop(0)
        
        self.last_data = data
    
    def detect_alerts(self, data: PLCData) -> List[Dict[str, Any]]:
        """Detect alert conditions"""
        
        alerts = []
        
        try:
            # High temperature alert
            if data.pump_temperature > 80:
                alerts.append({
                    "type": "high_temperature",
                    "severity": "warning",
                    "message": f"Pump temperature high: {data.pump_temperature:.1f}°C",
                    "timestamp": data.timestamp,
                    "value": data.pump_temperature
                })
            
            # High vibration alert
            max_vibration = max(data.vibration_x, data.vibration_y, data.vibration_z)
            if max_vibration > 0.5:  # 0.5 mm/s threshold
                alerts.append({
                    "type": "high_vibration",
                    "severity": "warning",
                    "message": f"High vibration detected: {max_vibration:.2f} mm/s",
                    "timestamp": data.timestamp,
                    "value": max_vibration
                })
            
            # Low quality alert
            if data.quality_score < 90:
                alerts.append({
                    "type": "low_quality",
                    "severity": "warning",
                    "message": f"Quality score low: {data.quality_score:.1f}%",
                    "timestamp": data.timestamp,
                    "value": data.quality_score
                })
            
            # System error alert
            if data.error_code != 0:
                alerts.append({
                    "type": "system_error",
                    "severity": "error",
                    "message": f"System error code: {data.error_code}",
                    "timestamp": data.timestamp,
                    "value": data.error_code
                })
            
            # Publish alerts if any
            if alerts and self.mqtt_client and self.connection_status["mqtt_connected"]:
                alert_payload = json.dumps({"alerts": alerts})
                self.mqtt_client.publish(
                    self.config.mqtt_topic_alerts,
                    alert_payload,
                    qos=self.config.mqtt_qos
                )
                
                for alert in alerts:
                    logger.warning(f"ALERT: {alert['message']}")
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error detecting alerts: {e}")
            return []
    
    async def main_loop(self):
        """Main data collection and processing loop"""
        
        logger.info("Starting main data collection loop")
        
        while self.running:
            try:
                # Read data from PLC
                plc_data = self.read_plc_data()
                
                if plc_data:
                    # Validate data
                    if self.validate_data(plc_data):
                        # Buffer data locally
                        self.buffer_data(plc_data)
                        
                        # Publish to MQTT
                        self.publish_data_to_mqtt(plc_data)
                        
                        # Check for alerts
                        self.detect_alerts(plc_data)
                        
                        logger.debug(f"Data processed: Pump={plc_data.pump_status}, Temp={plc_data.pump_temperature:.1f}°C")
                    
                    else:
                        logger.warning("Data validation failed - skipping publish")
                
                else:
                    logger.warning("Failed to read PLC data")
                
                # Wait for next poll
                await asyncio.sleep(self.config.plc_poll_interval)
                
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(5)  # Wait before retry
    
    def get_gateway_status(self) -> Dict[str, Any]:
        """Get gateway status information"""
        
        uptime = time.time() - self.stats["gateway_start_time"]
        
        return {
            "gateway_id": self.config.mqtt_client_id,
            "uptime_seconds": int(uptime),
            "connections": self.connection_status,
            "statistics": self.stats,
            "last_data_timestamp": self.last_data.timestamp if self.last_data else None,
            "buffer_size": len(self.data_buffer),
            "config": {
                "plc_host": self.config.plc_host,
                "plc_port": self.config.plc_port,
                "mqtt_broker": self.config.mqtt_broker,
                "mqtt_port": self.config.mqtt_port,
                "poll_interval": self.config.plc_poll_interval
            }
        }
    
    async def start(self):
        """Start the edge gateway"""
        
        logger.info("Starting Smart Factory Edge Gateway")
        
        # Setup connections
        plc_ok = self.setup_plc_connection()
        mqtt_ok = self.setup_mqtt_connection()
        
        if not plc_ok:
            logger.error("Failed to connect to PLC - cannot start gateway")
            return False
        
        if not mqtt_ok:
            logger.warning("Failed to connect to MQTT - data will be buffered locally")
        
        self.running = True
        
        # Start main loop
        await self.main_loop()
        
        return True
    
    def stop(self):
        """Stop the edge gateway"""
        
        logger.info("Stopping Smart Factory Edge Gateway")
        self.running = False
        
        # Disconnect clients
        if self.plc_client:
            self.plc_client.close()
            logger.info("PLC client disconnected")
        
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
            logger.info("MQTT client disconnected")

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    logger.info("Shutdown signal received. Stopping edge gateway...")
    sys.exit(0)

async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Smart Factory Edge Gateway")
    parser.add_argument("--config", help="Configuration file path")
    parser.add_argument("--plc-host", default="localhost", help="PLC hostname")
    parser.add_argument("--mqtt-broker", default="localhost", help="MQTT broker hostname")
    
    args = parser.parse_args()
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and start gateway
    gateway = SmartFactoryEdgeGateway(args.config)
    
    # Override config with command line args if provided
    if args.plc_host != "localhost":
        gateway.config.plc_host = args.plc_host
    if args.mqtt_broker != "localhost":
        gateway.config.mqtt_broker = args.mqtt_broker
    
    try:
        logger.info("="*60)
        logger.info("SMART FACTORY LITE - EDGE GATEWAY")
        logger.info("="*60)
        logger.info(f"PLC: {gateway.config.plc_host}:{gateway.config.plc_port}")
        logger.info(f"MQTT: {gateway.config.mqtt_broker}:{gateway.config.mqtt_port}")
        logger.info(f"Poll interval: {gateway.config.plc_poll_interval} seconds")
        logger.info("")
        logger.info("Press Ctrl+C to stop")
        logger.info("="*60)
        
        await gateway.start()
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Gateway error: {e}")
    finally:
        gateway.stop()
        logger.info("Smart Factory Edge Gateway shut down")

if __name__ == "__main__":
    asyncio.run(main())