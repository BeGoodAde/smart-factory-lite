#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 2: Edge Gateway
MQTT Gateway for Industrial IoT Data Collection and Preprocessing

This module implements an edge computing gateway that collects data from
the PLC via Modbus TCP and publishes it to MQTT for cloud integration.
"""

import asyncio
import json
import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pymodbus.client import ModbusTcpClient
import paho.mqtt.client as mqtt
from dataclasses import dataclass, asdict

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
class EdgeConfig:
    """Edge Gateway Configuration"""
    plc_host: str = "localhost"
    plc_port: int = 502
    mqtt_broker: str = "localhost"
    mqtt_port: int = 1883
    mqtt_topic_prefix: str = "smartfactory"
    polling_interval: float = 5.0
    device_id: int = 0

@dataclass
class SensorData:
    """Industrial sensor data structure"""
    timestamp: str
    device_id: str
    pump_status: int
    pump_speed: int
    temperature: float
    pressure: float
    flow_rate: float
    tank_level: int
    valve_position: int
    motor_current: float
    vibration_level: int
    alarm_status: int
    line_status: int
    production_count: int
    quality_index: int
    maintenance_hours: int
    energy_consumption: float

class SmartFactoryEdgeGateway:
    """Edge Gateway for Smart Factory IoT Data Collection"""
    
    def __init__(self, config: EdgeConfig = None):
        self.config = config or EdgeConfig()
        self.modbus_client = None
        self.mqtt_client = None
        self.is_running = False
        self.data_points_collected = 0
        self.last_successful_read = None
        self.connection_retries = 0
        self.max_retries = 5
        
        logger.info(f"🌐 Smart Factory Edge Gateway Initialized")
        logger.info(f"PLC: {self.config.plc_host}:{self.config.plc_port}")
        logger.info(f"MQTT: {self.config.mqtt_broker}:{self.config.mqtt_port}")
    
    def setup_modbus_connection(self) -> bool:
        """Setup Modbus TCP connection to PLC"""
        try:
            self.modbus_client = ModbusTcpClient(
                host=self.config.plc_host, 
                port=self.config.plc_port
            )
            
            connection = self.modbus_client.connect()
            if connection:
                logger.info("✅ Modbus TCP connection established")
                self.connection_retries = 0
                return True
            else:
                logger.error("❌ Failed to connect to PLC via Modbus TCP")
                return False
                
        except Exception as e:
            logger.error(f"❌ Modbus connection error: {e}")
            self.connection_retries += 1
            return False
    
    def setup_mqtt_connection(self) -> bool:
        """Setup MQTT connection to broker"""
        try:
            self.mqtt_client = mqtt.Client(client_id="smartfactory_edge_gateway")
            
            # MQTT event callbacks
            def on_connect(client, userdata, flags, rc):
                if rc == 0:
                    logger.info("✅ MQTT connection established")
                    client.subscribe(f"{self.config.mqtt_topic_prefix}/control/+")
                else:
                    logger.error(f"❌ MQTT connection failed with code {rc}")
            
            def on_disconnect(client, userdata, rc):
                logger.warning("⚠️ MQTT disconnected")
            
            def on_message(client, userdata, msg):
                self.handle_mqtt_command(msg)
            
            self.mqtt_client.on_connect = on_connect
            self.mqtt_client.on_disconnect = on_disconnect
            self.mqtt_client.on_message = on_message
            
            # Connect to MQTT broker
            self.mqtt_client.connect(self.config.mqtt_broker, self.config.mqtt_port, 60)
            self.mqtt_client.loop_start()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ MQTT connection error: {e}")
            return False
    
    def read_plc_data(self) -> Optional[SensorData]:
        """Read industrial data from PLC via Modbus"""
        try:
            if not self.modbus_client or not self.modbus_client.is_socket_open():
                if not self.setup_modbus_connection():
                    return None
            
            # Read holding registers (0-15) from device 0
            result = self.modbus_client.read_holding_registers(0, count=16, device_id=self.config.device_id)
            
            if result.isError():
                logger.error(f"❌ Modbus read error: {result}")
                return None
            
            registers = result.registers
            timestamp = datetime.now().isoformat()
            
            # Parse industrial sensor data
            sensor_data = SensorData(
                timestamp=timestamp,
                device_id=f"plc_{self.config.device_id:03d}",
                pump_status=registers[0],
                pump_speed=registers[1],
                temperature=registers[2] / 10.0,  # Convert to actual temperature
                pressure=registers[3] / 100.0,   # Convert to actual pressure
                flow_rate=registers[4] / 10.0,   # Convert to actual flow rate
                tank_level=registers[5],
                valve_position=registers[6],
                motor_current=registers[7] / 100.0,  # Convert to actual current
                vibration_level=registers[8],
                alarm_status=registers[9],
                line_status=registers[10],
                production_count=registers[11],
                quality_index=registers[12],
                maintenance_hours=registers[13],
                energy_consumption=registers[14] / 10.0  # Convert to actual energy
            )
            
            self.last_successful_read = datetime.now()
            self.data_points_collected += 1
            
            return sensor_data
            
        except Exception as e:
            logger.error(f"❌ PLC data read error: {e}")
            return None
    
    def publish_sensor_data(self, sensor_data: SensorData) -> bool:
        """Publish sensor data to MQTT"""
        try:
            if not self.mqtt_client:
                logger.error("❌ MQTT client not initialized")
                return False
            
            # Convert sensor data to JSON
            data_dict = asdict(sensor_data)
            json_payload = json.dumps(data_dict, indent=2)
            
            # Publish to main data topic
            main_topic = f"{self.config.mqtt_topic_prefix}/data/{sensor_data.device_id}"
            result = self.mqtt_client.publish(main_topic, json_payload, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.debug(f"📤 Data published to {main_topic}")
                
                # Publish individual sensor topics for specific monitoring
                self.publish_individual_sensors(sensor_data)
                return True
            else:
                logger.error(f"❌ MQTT publish failed: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"❌ MQTT publish error: {e}")
            return False
    
    def publish_individual_sensors(self, sensor_data: SensorData):
        """Publish individual sensor values for specific monitoring"""
        prefix = f"{self.config.mqtt_topic_prefix}/sensors/{sensor_data.device_id}"
        
        sensor_topics = {
            f"{prefix}/pump/status": sensor_data.pump_status,
            f"{prefix}/pump/speed": sensor_data.pump_speed,
            f"{prefix}/temperature": sensor_data.temperature,
            f"{prefix}/pressure": sensor_data.pressure,
            f"{prefix}/flow_rate": sensor_data.flow_rate,
            f"{prefix}/tank_level": sensor_data.tank_level,
            f"{prefix}/valve_position": sensor_data.valve_position,
            f"{prefix}/motor_current": sensor_data.motor_current,
            f"{prefix}/vibration": sensor_data.vibration_level,
            f"{prefix}/alarm": sensor_data.alarm_status,
            f"{prefix}/line_status": sensor_data.line_status,
            f"{prefix}/production_count": sensor_data.production_count,
            f"{prefix}/quality": sensor_data.quality_index,
            f"{prefix}/maintenance": sensor_data.maintenance_hours,
            f"{prefix}/energy": sensor_data.energy_consumption
        }
        
        for topic, value in sensor_topics.items():
            self.mqtt_client.publish(topic, str(value), qos=0)
    
    def handle_mqtt_command(self, msg):
        """Handle incoming MQTT commands"""
        try:
            topic = msg.topic
            payload = msg.payload.decode()
            
            logger.info(f"📥 Received command: {topic} = {payload}")
            
            # Parse control commands
            if "/control/" in topic:
                parts = topic.split("/")
                if len(parts) >= 3:
                    command_type = parts[-1]  # Last part is the command type
                    
                    # Handle pump control
                    if command_type == "pump":
                        self.handle_pump_control(payload)
                    elif command_type == "valve":
                        self.handle_valve_control(payload)
                    elif command_type == "line":
                        self.handle_line_control(payload)
                    else:
                        logger.warning(f"⚠️ Unknown command type: {command_type}")
            
        except Exception as e:
            logger.error(f"❌ Command handling error: {e}")
    
    def handle_pump_control(self, payload: str):
        """Handle pump control commands"""
        try:
            if payload.lower() in ["1", "on", "start", "true"]:
                self.write_plc_register(0, 1)  # Start pump
                logger.info("✅ Pump started via MQTT command")
            elif payload.lower() in ["0", "off", "stop", "false"]:
                self.write_plc_register(0, 0)  # Stop pump
                logger.info("✅ Pump stopped via MQTT command")
            else:
                logger.warning(f"⚠️ Invalid pump command: {payload}")
                
        except Exception as e:
            logger.error(f"❌ Pump control error: {e}")
    
    def handle_valve_control(self, payload: str):
        """Handle valve control commands"""
        try:
            valve_position = int(payload)
            if 0 <= valve_position <= 100:
                self.write_plc_register(6, valve_position)  # Set valve position
                logger.info(f"✅ Valve position set to {valve_position}% via MQTT command")
            else:
                logger.warning(f"⚠️ Invalid valve position: {valve_position}")
                
        except Exception as e:
            logger.error(f"❌ Valve control error: {e}")
    
    def handle_line_control(self, payload: str):
        """Handle production line control commands"""
        try:
            if payload.lower() in ["1", "on", "start", "true"]:
                self.write_plc_register(10, 1)  # Start production line
                logger.info("✅ Production line started via MQTT command")
            elif payload.lower() in ["0", "off", "stop", "false"]:
                self.write_plc_register(10, 0)  # Stop production line
                logger.info("✅ Production line stopped via MQTT command")
            else:
                logger.warning(f"⚠️ Invalid line command: {payload}")
                
        except Exception as e:
            logger.error(f"❌ Line control error: {e}")
    
    def write_plc_register(self, address: int, value: int) -> bool:
        """Write value to PLC register"""
        try:
            if not self.modbus_client or not self.modbus_client.is_socket_open():
                if not self.setup_modbus_connection():
                    return False
            
            result = self.modbus_client.write_register(address, value, device_id=self.config.device_id)
            
            if result.isError():
                logger.error(f"❌ Modbus write error: {result}")
                return False
            
            logger.debug(f"✅ Register {address} set to {value}")
            return True
            
        except Exception as e:
            logger.error(f"❌ PLC write error: {e}")
            return False
    
    def publish_gateway_status(self):
        """Publish edge gateway health status"""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "gateway_id": "edge_gateway_001",
                "status": "online" if self.is_running else "offline",
                "data_points_collected": self.data_points_collected,
                "last_successful_read": self.last_successful_read.isoformat() if self.last_successful_read else None,
                "connection_retries": self.connection_retries,
                "plc_connected": self.modbus_client.is_socket_open() if self.modbus_client else False,
                "mqtt_connected": self.mqtt_client.is_connected() if self.mqtt_client else False
            }
            
            status_topic = f"{self.config.mqtt_topic_prefix}/gateway/status"
            self.mqtt_client.publish(status_topic, json.dumps(status), qos=1)
            
        except Exception as e:
            logger.error(f"❌ Status publish error: {e}")
    
    async def run_data_collection_loop(self):
        """Main data collection loop"""
        logger.info("🚀 Starting data collection loop...")
        
        while self.is_running:
            try:
                # Read data from PLC
                sensor_data = self.read_plc_data()
                
                if sensor_data:
                    # Publish to MQTT
                    success = self.publish_sensor_data(sensor_data)
                    
                    if success:
                        logger.info(f"📊 Data point {self.data_points_collected}: "
                                  f"Pump={sensor_data.pump_status}, "
                                  f"Temp={sensor_data.temperature:.1f}°C, "
                                  f"Pressure={sensor_data.pressure:.2f}bar")
                    else:
                        logger.warning("⚠️ Failed to publish sensor data")
                else:
                    logger.warning("⚠️ Failed to read PLC data")
                    
                    # Retry connection if too many failures
                    if self.connection_retries >= self.max_retries:
                        logger.info("🔄 Attempting to reconnect to PLC...")
                        await asyncio.sleep(5)
                        self.setup_modbus_connection()
                
                # Publish gateway status every 10 data points
                if self.data_points_collected % 10 == 0:
                    self.publish_gateway_status()
                
                # Wait for next polling interval
                await asyncio.sleep(self.config.polling_interval)
                
            except Exception as e:
                logger.error(f"❌ Data collection loop error: {e}")
                await asyncio.sleep(5)
    
    async def start(self):
        """Start the edge gateway"""
        logger.info("🌐 Starting Smart Factory Edge Gateway...")
        
        # Setup connections
        modbus_ok = self.setup_modbus_connection()
        mqtt_ok = self.setup_mqtt_connection()
        
        if not modbus_ok:
            logger.error("❌ Failed to connect to PLC - continuing with retry logic")
        
        if not mqtt_ok:
            logger.error("❌ Failed to connect to MQTT broker - exiting")
            return
        
        # Start main loop
        self.is_running = True
        
        try:
            await self.run_data_collection_loop()
        except KeyboardInterrupt:
            logger.info("⏹️ Shutdown requested")
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the edge gateway"""
        logger.info("⏹️ Stopping Edge Gateway...")
        
        self.is_running = False
        
        # Cleanup connections
        if self.modbus_client:
            self.modbus_client.close()
            logger.info("✅ Modbus connection closed")
        
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
            logger.info("✅ MQTT connection closed")
        
        logger.info("✅ Edge Gateway stopped successfully")

async def main():
    """Main entry point"""
    try:
        # Create configuration
        config = EdgeConfig()
        
        # Create and start edge gateway
        gateway = SmartFactoryEdgeGateway(config)
        await gateway.start()
        
    except Exception as e:
        logger.error(f"❌ Edge Gateway startup error: {e}")

if __name__ == "__main__":
    print("🌐 Smart Factory Lite - Edge Gateway")
    print("=" * 50)
    print("🔗 Connecting PLC to Cloud via MQTT")
    print("📊 Real-time industrial data collection")
    print("🚀 Starting edge computing gateway...")
    print()
    
    # Run the async main function
    asyncio.run(main())
