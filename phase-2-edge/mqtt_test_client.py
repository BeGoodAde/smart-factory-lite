#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 2: MQTT Test Client
Test client for MQTT communication with edge gateway

This module provides comprehensive testing for MQTT communication
including data subscription, command publishing, and connection testing.
"""

import json
import time
import logging
import sys
from datetime import datetime
from typing import Dict, Any, Optional

# MQTT Client
try:
    import paho.mqtt.client as mqtt
    from paho.mqtt.client import MQTTv311
    MQTT_AVAILABLE = True
except ImportError:
    print("Error: paho-mqtt not available")
    print("Please install paho-mqtt: pip install paho-mqtt")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MQTTTestClient:
    """Comprehensive MQTT test client for Smart Factory"""
    
    def __init__(self, broker: str = "localhost", port: int = 1883):
        self.broker = broker
        self.port = port
        self.client = None
        self.connected = False
        
        # Topics
        self.topics = {
            "data": "factory/pump/data",
            "status": "factory/pump/status", 
            "command": "factory/pump/command",
            "alerts": "factory/pump/alerts"
        }
        
        # Message counters
        self.message_counts = {
            "data": 0,
            "status": 0,
            "alerts": 0,
            "total": 0
        }
        
        # Latest messages
        self.latest_messages = {}
        
        logger.info(f"MQTT Test Client initialized for {broker}:{port}")
    
    def setup_client(self) -> bool:
        """Setup MQTT client with callbacks"""
        
        try:
            self.client = mqtt.Client(
                client_id="smart_factory_test_client",
                protocol=MQTTv311,
                clean_session=True
            )
            
            # Set callbacks
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_message = self.on_message
            self.client.on_subscribe = self.on_subscribe
            self.client.on_publish = self.on_publish
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup MQTT client: {e}")
            return False
    
    def connect(self) -> bool:
        """Connect to MQTT broker"""
        
        if not self.setup_client():
            return False
        
        try:
            logger.info(f"Connecting to MQTT broker at {self.broker}:{self.port}...")
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_start()
            
            # Wait for connection
            timeout = 10
            while not self.connected and timeout > 0:
                time.sleep(0.5)
                timeout -= 0.5
            
            if self.connected:
                logger.info("Successfully connected to MQTT broker")
                return True
            else:
                logger.error("Failed to connect to MQTT broker (timeout)")
                return False
                
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            self.connected = False
            logger.info("Disconnected from MQTT broker")
    
    def on_connect(self, client, userdata, flags, rc):
        """Connection callback"""
        
        if rc == 0:
            self.connected = True
            logger.info("Connected to MQTT broker")
            
            # Subscribe to all topics
            for topic_name, topic_path in self.topics.items():
                if topic_name != "command":  # Don't subscribe to command topic
                    client.subscribe(topic_path, qos=1)
                    logger.info(f"Subscribed to {topic_path}")
        else:
            logger.error(f"Failed to connect to MQTT broker: {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        """Disconnection callback"""
        
        self.connected = False
        if rc != 0:
            logger.warning(f"Unexpected MQTT disconnection: {rc}")
        else:
            logger.info("MQTT disconnection")
    
    def on_subscribe(self, client, userdata, mid, granted_qos):
        """Subscription callback"""
        logger.debug(f"Subscription confirmed with QoS {granted_qos}")
    
    def on_publish(self, client, userdata, mid):
        """Publish callback"""
        logger.debug(f"Message published: {mid}")
    
    def on_message(self, client, userdata, msg):
        """Message received callback"""
        
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode())
            timestamp = datetime.now().isoformat()
            
            # Store latest message
            self.latest_messages[topic] = {
                "payload": payload,
                "timestamp": timestamp,
                "qos": msg.qos,
                "retain": msg.retain
            }
            
            # Update counters
            self.message_counts["total"] += 1
            
            if topic == self.topics["data"]:
                self.message_counts["data"] += 1
                self.handle_data_message(payload)
                
            elif topic == self.topics["status"]:
                self.message_counts["status"] += 1
                self.handle_status_message(payload)
                
            elif topic == self.topics["alerts"]:
                self.message_counts["alerts"] += 1
                self.handle_alert_message(payload)
            
            logger.info(f"Received message on {topic}")
            
        except Exception as e:
            logger.error(f"Error processing message from {msg.topic}: {e}")
    
    def handle_data_message(self, payload: Dict[str, Any]):
        """Handle data messages from edge gateway"""
        
        try:
            # Extract key data points
            pump_status = payload.get("pump_status", "UNKNOWN")
            pump_temp = payload.get("pump_temperature", 0)
            pump_speed = payload.get("pump_speed", 0)
            production_count = payload.get("production_count", 0)
            timestamp = payload.get("timestamp", "")
            
            logger.info(f"DATA: Status={pump_status}, Temp={pump_temp:.1f}°C, Speed={pump_speed}RPM, Count={production_count}")
            
        except Exception as e:
            logger.error(f"Error handling data message: {e}")
    
    def handle_status_message(self, payload: Dict[str, Any]):
        """Handle status messages from edge gateway"""
        
        try:
            pump_running = payload.get("pump_running", False)
            line_running = payload.get("line_running", False)
            has_errors = payload.get("has_errors", False)
            production_count = payload.get("production_count", 0)
            
            status_text = "RUNNING" if pump_running else "STOPPED"
            error_text = " (ERRORS)" if has_errors else ""
            
            logger.info(f"STATUS: {status_text}{error_text}, Production: {production_count}")
            
        except Exception as e:
            logger.error(f"Error handling status message: {e}")
    
    def handle_alert_message(self, payload: Dict[str, Any]):
        """Handle alert messages from edge gateway"""
        
        try:
            alerts = payload.get("alerts", [])
            
            for alert in alerts:
                alert_type = alert.get("type", "unknown")
                severity = alert.get("severity", "info")
                message = alert.get("message", "No message")
                
                logger.warning(f"ALERT [{severity.upper()}]: {alert_type} - {message}")
            
        except Exception as e:
            logger.error(f"Error handling alert message: {e}")
    
    def send_command(self, command: str, parameters: Optional[Dict[str, Any]] = None) -> bool:
        """Send command to edge gateway"""
        
        if not self.connected:
            logger.error("Not connected to MQTT broker")
            return False
        
        try:
            command_payload = {
                "command": command,
                "parameters": parameters or {},
                "timestamp": datetime.now().isoformat(),
                "client_id": "test_client"
            }
            
            result = self.client.publish(
                self.topics["command"],
                json.dumps(command_payload),
                qos=1
            )
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"Command sent: {command}")
                return True
            else:
                logger.error(f"Failed to send command: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending command: {e}")
            return False
    
    def start_pump(self) -> bool:
        """Send start pump command"""
        return self.send_command("start_pump")
    
    def stop_pump(self) -> bool:
        """Send stop pump command"""
        return self.send_command("stop_pump")
    
    def set_pump_speed(self, speed: int) -> bool:
        """Send set pump speed command"""
        return self.send_command("set_pump_speed", {"speed": speed})
    
    def print_statistics(self):
        """Print message statistics"""
        
        print("\n" + "="*50)
        print("MQTT MESSAGE STATISTICS")
        print("="*50)
        print(f"Total messages received: {self.message_counts['total']}")
        print(f"Data messages: {self.message_counts['data']}")
        print(f"Status messages: {self.message_counts['status']}")
        print(f"Alert messages: {self.message_counts['alerts']}")
        print()
        
        if self.latest_messages:
            print("LATEST MESSAGES:")
            for topic, msg_info in self.latest_messages.items():
                print(f"  {topic}: {msg_info['timestamp']}")
        
        print("="*50)
    
    def print_latest_data(self):
        """Print latest data message in detail"""
        
        data_topic = self.topics["data"]
        if data_topic in self.latest_messages:
            payload = self.latest_messages[data_topic]["payload"]
            timestamp = self.latest_messages[data_topic]["timestamp"]
            
            print("\n" + "="*50)
            print("LATEST SENSOR DATA")
            print("="*50)
            print(f"Received: {timestamp}")
            print(f"Gateway: {payload.get('gateway_id', 'Unknown')}")
            print()
            print("PUMP DATA:")
            print(f"  Status: {payload.get('pump_status')} (0=OFF, 1=ON, 2=FAULT)")
            print(f"  Speed: {payload.get('pump_speed')} RPM")
            print(f"  Temperature: {payload.get('pump_temperature'):.1f} °C")
            print(f"  Pressure: {payload.get('pump_pressure'):.2f} bar")
            print(f"  Flow Rate: {payload.get('pump_flow_rate'):.1f} L/min")
            print()
            print("PRODUCTION DATA:")
            print(f"  Line Status: {payload.get('line_status')} (0=STOPPED, 1=RUNNING)")
            print(f"  Production Count: {payload.get('production_count')}")
            print(f"  Quality Score: {payload.get('quality_score'):.1f}%")
            print()
            print("ENVIRONMENTAL DATA:")
            print(f"  Ambient Temperature: {payload.get('ambient_temperature'):.1f} °C")
            print(f"  Humidity: {payload.get('humidity'):.1f}%")
            print(f"  Vibration X: {payload.get('vibration_x'):.3f} mm/s")
            print(f"  Vibration Y: {payload.get('vibration_y'):.3f} mm/s")
            print(f"  Vibration Z: {payload.get('vibration_z'):.3f} mm/s")
            print()
            print("SYSTEM DATA:")
            print(f"  System Status: {payload.get('system_status')}")
            print(f"  Error Code: {payload.get('error_code')}")
            print(f"  Uptime: {payload.get('uptime_hours')} hours")
            print(f"  Energy Consumption: {payload.get('energy_consumption'):.1f} kWh")
            print("="*50)
        else:
            print("No data messages received yet")
    
    def run_interactive_test(self):
        """Run interactive test mode"""
        
        print("\n" + "="*60)
        print("SMART FACTORY LITE - MQTT INTERACTIVE TEST")
        print("="*60)
        
        if not self.connect():
            print("❌ Cannot connect to MQTT broker")
            print("   Make sure the MQTT broker is running:")
            print("   Docker: docker run -it -p 1883:1883 eclipse-mosquitto")
            print("   Local: mosquitto -p 1883")
            return
        
        try:
            print("✅ Connected to MQTT broker")
            print("📡 Subscribing to topics...")
            print("🔄 Waiting for messages...")
            print()
            print("COMMANDS:")
            print("  1 - Start pump")
            print("  2 - Stop pump")  
            print("  3 - Set pump speed")
            print("  s - Show statistics")
            print("  d - Show latest data")
            print("  q - Quit")
            print()
            
            while True:
                try:
                    command = input("Enter command: ").strip().lower()
                    
                    if command == "q":
                        break
                    elif command == "1":
                        self.start_pump()
                    elif command == "2":
                        self.stop_pump()
                    elif command == "3":
                        try:
                            speed = int(input("Enter pump speed (RPM): "))
                            self.set_pump_speed(speed)
                        except ValueError:
                            print("Invalid speed value")
                    elif command == "s":
                        self.print_statistics()
                    elif command == "d":
                        self.print_latest_data()
                    else:
                        print("Unknown command")
                        
                except EOFError:
                    break
                except KeyboardInterrupt:
                    break
                    
        except Exception as e:
            logger.error(f"Interactive test error: {e}")
            
        finally:
            self.disconnect()
            print("\n🔌 Disconnected from MQTT broker")
    
    def run_monitoring_test(self, duration: int = 60):
        """Run monitoring test for specified duration"""
        
        print(f"\n📊 Running monitoring test for {duration} seconds...")
        
        if not self.connect():
            print("❌ Cannot connect to MQTT broker")
            return
        
        try:
            start_time = time.time()
            last_report = start_time
            
            while time.time() - start_time < duration:
                current_time = time.time()
                
                # Report every 10 seconds
                if current_time - last_report >= 10:
                    elapsed = int(current_time - start_time)
                    remaining = duration - elapsed
                    
                    print(f"⏱️  {elapsed}s elapsed, {remaining}s remaining")
                    print(f"📨 Messages: {self.message_counts['total']} total, {self.message_counts['data']} data")
                    
                    last_report = current_time
                
                time.sleep(1)
            
            print(f"\n✅ Monitoring test completed")
            self.print_statistics()
            
        except KeyboardInterrupt:
            print("\n⏹️  Monitoring test stopped")
            
        finally:
            self.disconnect()

def main():
    """Main test function"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Smart Factory MQTT Test Client")
    parser.add_argument("--broker", default="localhost", help="MQTT broker hostname")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--interactive", action="store_true", help="Run interactive test")
    parser.add_argument("--monitor", type=int, help="Monitor for specified seconds")
    parser.add_argument("--start-pump", action="store_true", help="Send start pump command")
    parser.add_argument("--stop-pump", action="store_true", help="Send stop pump command")
    
    args = parser.parse_args()
    
    # Create test client
    client = MQTTTestClient(args.broker, args.port)
    
    if args.interactive:
        # Run interactive test
        client.run_interactive_test()
        
    elif args.monitor:
        # Run monitoring test
        client.run_monitoring_test(args.monitor)
        
    elif args.start_pump:
        # Send start pump command
        if client.connect():
            client.start_pump()
            time.sleep(2)
            client.disconnect()
        
    elif args.stop_pump:
        # Send stop pump command
        if client.connect():
            client.stop_pump()
            time.sleep(2)
            client.disconnect()
    
    else:
        # Default: run interactive test
        print("Starting MQTT test client...")
        print("Use --interactive for interactive mode")
        print("Use --monitor <seconds> for monitoring mode")
        print("Use --help for all options")
        
        client.run_interactive_test()

if __name__ == "__main__":
    main()