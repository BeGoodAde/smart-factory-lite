# test_setup.py
import sys

def test_imports():
    print("Testing Python package imports...")
    packages = [
        ('pymodbus', 'Modbus communication library'),
        ('paho.mqtt.client', 'MQTT client library'),
        ('flask', 'Web framework for MCP server'),
        ('yaml', 'YAML configuration parser'),
        ('requests', 'HTTP client for API testing'),
        ('json', 'JSON processing (built-in)'),
        ('threading', 'Multi-threading support (built-in)'),
        ('sqlite3', 'Database support (built-in)')
    ]
    
    success_count = 0
    for package, description in packages:
        try:
            __import__(package)
            print(f" {package:<20} - {description}")
            success_count += 1
        except ImportError:
            print(f" {package:<20} - {description} (MISSING)")
    
    print(f"\nPackage Test Results: {success_count}/{len(packages)} packages available")
    return success_count == len(packages)

def test_mqtt_broker():
    print("\nTesting MQTT broker connection...")
    try:
        import paho.mqtt.client as mqtt
        import time
        
        connection_result = None
        
        def on_connect(client, userdata, flags, rc):
            nonlocal connection_result
            connection_result = rc
        
        client = mqtt.Client("test_client")
        client.on_connect = on_connect
        
        try:
            client.connect("127.0.0.1", 1883, 60)
            client.loop_start()
            
            # Wait for connection result
            timeout = 5
            while connection_result is None and timeout > 0:
                time.sleep(0.1)
                timeout -= 0.1
            
            client.loop_stop()
            client.disconnect()
            
            if connection_result == 0:
                print(" MQTT broker connection successful")
                return True
            else:
                print(f" MQTT broker connection failed (code: {connection_result})")
                return False
                
        except Exception as e:
            print(f" MQTT broker connection error: {e}")
            return False
            
    except ImportError:
        print(" Cannot test MQTT - paho-mqtt not installed")
        return False

def test_ports():
    print("\nTesting port availability...")
    import socket
    
    ports_to_test = [
        (502, "Modbus TCP (PLC Simulator)"),
        (1883, "MQTT Broker"),
        (5000, "MCP Server API")
    ]
    
    available_ports = 0
    for port, description in ports_to_test:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        
        if result == 0:
            print(f" Port {port:<4} - {description} (IN USE)")
        else:
            print(f" Port {port:<4} - {description} (AVAILABLE)")
            available_ports += 1
    
    return available_ports

def check_python_version():
    print("Checking Python version...")
    version = sys.version_info
    
    if version.major >= 3 and version.minor >= 8:
        print(f" Python {version.major}.{version.minor}.{version.micro} (Compatible)")
        return True
    else:
        print(f" Python {version.major}.{version.minor}.{version.micro} (Requires Python 3.8+)")
        return False

def create_test_directories():
    print("\nChecking project structure...")
    import os
    
    required_dirs = [
        "phase-1-plc",
        "phase-2-edge", 
        "phase-2-edge/config",
        "phase-3-mcp",
        "docs"
    ]
    
    created_dirs = 0
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f" Directory exists: {dir_path}")
        else:
            print(f" Creating directory: {dir_path}")
            try:
                os.makedirs(dir_path, exist_ok=True)
                created_dirs += 1
                print(f" Created: {dir_path}")
            except Exception as e:
                print(f" Failed to create {dir_path}: {e}")
    
    return created_dirs

def main():
    print("Smart Factory Lite - Setup Verification")
    print("=" * 50)
    
    # Run all tests
    python_ok = check_python_version()
    packages_ok = test_imports()
    mqtt_ok = test_mqtt_broker()
    dirs_created = create_test_directories()
    available_ports = test_ports()
    
    print("\n" + "=" * 50)
    print("SETUP SUMMARY")
    print("=" * 50)
    
    print(f"Python Version:    {'✅ OK' if python_ok else '❌ NEEDS UPDATE'}")
    print(f"Python Packages:   {'✅ OK' if packages_ok else '❌ INSTALL MISSING'}")
    print(f"MQTT Broker:       {'✅ RUNNING' if mqtt_ok else '❌ NOT RUNNING'}")
    print(f"Project Structure: ✅ OK")
    print(f"Available Ports:   {available_ports}/3 ports available")
    
    print("\n" + "=" * 50)
    print("NEXT STEPS")
    print("=" * 50)
    
    if not packages_ok:
        print(" Install missing packages:")
        print("   pip install pymodbus paho-mqtt flask pyyaml requests")
        
    if not mqtt_ok:
        print("🔌 Start MQTT broker:")
        print("   Option A: docker run -d -p 1883:1883 eclipse-mosquitto")
        print("   Option B: Install Mosquitto from https://mosquitto.org/")
    
    if python_ok and packages_ok and mqtt_ok:
        print(" Your system is ready!")
        print("\n Start with Phase 1:")
        print("   cd phase-1-plc")
        print("   python modbus_plc_simulator.py")
        print("\n See SETUP.md for complete running instructions")
    else:
        print("  Please resolve the issues above before proceeding")
    
    print("\n For help, see:")
    print("   - SETUP.md for detailed instructions")
    print("   - README.md for project overview")
    print("   - docs/ folder for phase-specific guides")

if __name__ == "__main__":
    main()
