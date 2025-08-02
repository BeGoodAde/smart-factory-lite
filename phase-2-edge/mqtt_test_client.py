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
            print(f" Failed to connect, return code {rc}")
    
    def on_message(self, client, userdata, msg):
        try:
            topic = msg.topic
            payload = msg.payload.decode()
            
            print(f"\n Message received:")
            print(f"   Topic: {topic}")
            
            # Try to parse as JSON for better formatting
            try:
                data = json.loads(payload)
                print(f"   Data: {json.dumps(data, indent=2)}")
            except:
                print(f"   Payload: {payload}")
                
        except Exception as e:
            print(f" Error processing message: {e}")
    
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client.connect(self.broker_host, self.broker_port, 60)
            self.client.loop_start()
            return True
        except Exception as e:
            print(f" Connection failed: {e}")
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
            print(f" Sent command '{command_type}' to {topic}")
        else:
            print(f" Failed to send command, error code: {result.rc}")
    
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
