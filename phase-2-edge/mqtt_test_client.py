#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 2: MQTT Test Client
Test client for MQTT communication and edge gateway interaction

This module tests MQTT communication with the edge gateway.
"""

import json
import time
import logging
from typing import Dict, Any
from paho.mqtt.client import Client as MqttClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MQTTTestClient:
    """Test client for MQTT communication"""
    
    def __init__(self, broker: str = "localhost", port: int = 1883):
        self.broker = broker
        self.port = port
        self.client = None
        self.connected = False
        self.received_messages = []
    
    def connect(self) -> bool:
        """Connect to MQTT broker"""
        try:
            self.client = MqttClient()
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_start()
            
            # Wait for connection
            timeout = 10
            start_time = time.time()
            while not self.connected and (time.time() - start_time) < timeout:
                time.sleep(0.1)
            
            if self.connected:
                logger.info(f"✅ Connected to MQTT broker at {self.broker}:{self.port}")
                return True
            else:
                logger.error("❌ Failed to connect to MQTT broker")
                return False
                
        except Exception as e:
            logger.error(f"❌ MQTT connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("🔌 Disconnected from MQTT broker")
    
    def _on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            self.connected = True
            logger.info("✅ Connected to MQTT broker")
        else:
            logger.error(f"❌ MQTT connection failed with code {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        """MQTT disconnect callback"""
        self.connected = False
        logger.warning("⚠️ Disconnected from MQTT broker")
    
    def _on_message(self, client, userdata, msg):
        """Handle incoming MQTT messages"""
        try:
            topic = msg.topic
            payload = msg.payload.decode()
            timestamp = time.time()
            
            # Try to parse JSON
            try:
                data = json.loads(payload)
                message = {
                    'timestamp': timestamp,
                    'topic': topic,
                    'data': data
                }
            except json.JSONDecodeError:
                message = {
                    'timestamp': timestamp,
                    'topic': topic,
                    'raw_payload': payload
                }
            
            self.received_messages.append(message)
            logger.info(f"📨 Received message on {topic}")
            
        except Exception as e:
            logger.error(f"❌ Error processing message: {e}")
    
    def subscribe_to_topics(self):
        """Subscribe to all factory topics"""
        topics = [
            "factory/pump/data",
            "factory/pump/status",
            "factory/pump/alerts",
            "factory/diagnostics"
        ]
        
        for topic in topics:
            self.client.subscribe(topic)
            logger.info(f"📡 Subscribed to {topic}")
    
    def send_pump_command(self, device: str, command: str, value: int = 0):
        """Send pump control command"""
        command_data = {
            'timestamp': time.time(),
            'type': command,
            'device': device,
            'value': value,
            'source': 'mqtt_test_client'
        }
        
        topic = "factory/pump/command"
        payload = json.dumps(command_data)
        
        self.client.publish(topic, payload)
        logger.info(f"📤 Sent command: {command} to {device} (value: {value})")
    
    def test_pump_operations(self):
        """Test pump control operations"""
        logger.info("🔧 Testing Pump Operations...")
        
        # Start pump 1
        self.send_pump_command("pump_1", "start_pump", 75)
        time.sleep(2)
        
        # Start pump 2
        self.send_pump_command("pump_2", "start_pump", 50)
        time.sleep(2)
        
        # Change pump 1 speed
        self.send_pump_command("pump_1", "set_speed", 90)
        time.sleep(2)
        
        # Stop pump 2
        self.send_pump_command("pump_2", "stop_pump")
        time.sleep(2)
        
        # Stop pump 1
        self.send_pump_command("pump_1", "stop_pump")
        time.sleep(1)
        
        logger.info("✅ Pump operation tests completed")
    
    def monitor_data_stream(self, duration: int = 30):
        """Monitor incoming data stream"""
        logger.info(f"📊 Monitoring data stream for {duration} seconds...")
        
        start_time = time.time()
        initial_count = len(self.received_messages)
        
        while time.time() - start_time < duration:
            current_count = len(self.received_messages)
            new_messages = current_count - initial_count
            
            if new_messages > 0:
                # Display latest message summary
                latest_msg = self.received_messages[-1]
                if 'data' in latest_msg and 'data' in latest_msg['data']:
                    data = latest_msg['data']['data']
                    logger.info(
                        f"📈 Latest Data - "
                        f"Pump1: {'ON' if data.get('pump_1_status', 0) else 'OFF'}, "
                        f"Temp: {data.get('system_temp', 0):.1f}°C, "
                        f"Flow: {data.get('flow_rate', 0):.1f} L/min"
                    )
            
            time.sleep(5)
        
        total_messages = len(self.received_messages) - initial_count
        logger.info(f"📊 Monitoring complete. Received {total_messages} messages")
    
    def display_message_summary(self):
        """Display summary of received messages"""
        if not self.received_messages:
            logger.info("📭 No messages received")
            return
        
        logger.info(f"📊 Message Summary ({len(self.received_messages)} total):")
        
        # Group by topic
        topics = {}
        for msg in self.received_messages:
            topic = msg['topic']
            if topic not in topics:
                topics[topic] = 0
            topics[topic] += 1
        
        for topic, count in topics.items():
            logger.info(f"   {topic}: {count} messages")
        
        # Display latest data message
        data_messages = [msg for msg in self.received_messages if 'factory/pump/data' in msg['topic']]
        if data_messages:
            latest_data = data_messages[-1]
            if 'data' in latest_data and 'data' in latest_data['data']:
                data = latest_data['data']['data']
                logger.info("📈 Latest sensor readings:")
                logger.info(f"   System Temperature: {data.get('system_temp', 0):.1f}°C")
                logger.info(f"   Flow Rate: {data.get('flow_rate', 0):.1f} L/min")
                logger.info(f"   Power Consumption: {data.get('power_consumption', 0)} W")
                logger.info(f"   Pump 1 Status: {'ON' if data.get('pump_1_status', 0) else 'OFF'}")
                logger.info(f"   Pump 2 Status: {'ON' if data.get('pump_2_status', 0) else 'OFF'}")
    
    def interactive_test(self):
        """Interactive test mode"""
        logger.info("🎮 Entering interactive test mode...")
        logger.info("Commands: start1, start2, stop1, stop2, speed1 <value>, speed2 <value>, quit")
        
        while True:
            try:
                command = input("\n🎛️ Enter command: ").strip().lower()
                
                if command == "quit":
                    break
                elif command == "start1":
                    self.send_pump_command("pump_1", "start_pump", 75)
                elif command == "start2":
                    self.send_pump_command("pump_2", "start_pump", 75)
                elif command == "stop1":
                    self.send_pump_command("pump_1", "stop_pump")
                elif command == "stop2":
                    self.send_pump_command("pump_2", "stop_pump")
                elif command.startswith("speed1"):
                    parts = command.split()
                    if len(parts) == 2:
                        speed = int(parts[1])
                        self.send_pump_command("pump_1", "set_speed", speed)
                elif command.startswith("speed2"):
                    parts = command.split()
                    if len(parts) == 2:
                        speed = int(parts[1])
                        self.send_pump_command("pump_2", "set_speed", speed)
                else:
                    logger.info("❓ Unknown command")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"❌ Command error: {e}")

def main():
    """Main test function"""
    print("📡 Smart Factory Lite - MQTT Test Client")
    print("=" * 50)
    
    client = MQTTTestClient()
    
    try:
        if not client.connect():
            print("❌ Cannot connect to MQTT broker. Make sure broker is running.")
            return
        
        # Subscribe to topics
        client.subscribe_to_topics()
        time.sleep(1)
        
        # Test menu
        while True:
            print("\n🔧 Test Options:")
            print("1. Test pump operations")
            print("2. Monitor data stream (30s)")
            print("3. Interactive test mode")
            print("4. Display message summary")
            print("5. Exit")
            
            choice = input("\nSelect option (1-5): ").strip()
            
            if choice == "1":
                client.test_pump_operations()
            elif choice == "2":
                client.monitor_data_stream(30)
            elif choice == "3":
                client.interactive_test()
            elif choice == "4":
                client.display_message_summary()
            elif choice == "5":
                break
            else:
                print("❓ Invalid option")
        
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"❌ Test error: {e}")
    finally:
        client.disconnect()

if __name__ == "__main__":
    main()
