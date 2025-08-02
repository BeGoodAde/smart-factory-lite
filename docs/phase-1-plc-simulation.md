# Phase 1: Industrial Edge - PLC Simulation with Modbus TCP

## 🎯 Objective

Simulate a basic industrial machine (e.g., a pump) and expose its operational data (status, temperature) using the Modbus TCP protocol. This phase establishes the "physical" data source for our smart factory system.

## 📋 Prerequisites

- Windows 10/11 computer
- Administrative privileges for software installation
- Basic understanding of industrial automation concepts

## 🔧 Technologies Used

- **PLC**: Simulated using Modbus Slave software
- **Protocol**: Modbus TCP/IP
- **Port**: 502 (standard Modbus TCP port)

## 📝 Step-by-Step Instructions

### Step 1: Install Modbus Slave Simulator

#### Option A: ModbusPal (Free, Java-based)
1. Download ModbusPal from [modbuspal.sourceforge.net](https://modbuspal.sourceforge.net/)
2. Extract the ZIP file to a folder (e.g., `C:\ModbusPal`)
3. Ensure Java is installed on your system
4. Run `ModbusPal.jar`

#### Option B: Modbus Slave by Witte Software (Commercial with trial)
1. Download from [Witte Software website](https://www.wittesoftware.com/modbus-slave)
2. Install the application
3. Run with trial license

#### Option C: pyModbusSlave (Python-based, Free)
1. Install Python 3.8+ if not already installed
2. Install pyModbus: `pip install pymodbus`
3. Use the provided Python script (see Step 3 below)

### Step 2: Configure the Modbus Slave (Using ModbusPal)

1. **Launch ModbusPal**
   - Open ModbusPal.jar
   - The main interface will appear

2. **Configure TCP Connection**
   - Click on "Add" → "Modbus TCP"
   - Set Port: `502`
   - Set IP Address: `0.0.0.0` (listen on all interfaces)
   - Click "OK"

3. **Create a Slave Device**
   - Right-click in the left panel
   - Select "Add slave"
   - Set Slave ID: `1`
   - Name: `PumpController`

4. **Define Data Registers**
   - Right-click on the slave → "Add holding register"
   - Register 1 (Address 0): 
     - Name: `PumpStatus`
     - Address: `0`
     - Initial Value: `0` (OFF)
   - Register 2 (Address 1):
     - Name: `PumpTemperature`
     - Address: `1`
     - Initial Value: `250` (25.0°C scaled by 10)

5. **Start the Server**
   - Click the "Play" button in the toolbar
   - The status should show "Running"

### Step 3: Alternative Python-based Modbus Server

If you prefer a code-based approach, use this Python script:

```python
# modbus_plc_simulator.py
from pymodbus.server.sync import StartTcpServer
from pymodbus.device import ModbusDeviceIdentification
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext
import threading
import time
import random
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger()

class PLCSimulator:
    def __init__(self):
        # Initialize data store
        # Holding registers: address 0-99
        self.store = ModbusSlaveContext(
            di=ModbusSequentialDataBlock(0, [0]*100),  # Discrete inputs
            co=ModbusSequentialDataBlock(0, [0]*100),  # Coils
            hr=ModbusSequentialDataBlock(0, [0]*100),  # Holding registers
            ir=ModbusSequentialDataBlock(0, [0]*100)   # Input registers
        )
        
        # Initial values
        self.store.setValues(3, 0, [0])    # Pump Status: OFF
        self.store.setValues(3, 1, [250])  # Pump Temperature: 25.0°C
        
        self.context = ModbusServerContext(slaves={1: self.store}, single=False)
        self.running = False
        
    def start_server(self):
        """Start the Modbus TCP server"""
        # Device identification
        identity = ModbusDeviceIdentification()
        identity.VendorName = 'Smart Factory Lite'
        identity.ProductCode = 'PLC-SIM'
        identity.VendorUrl = 'https://github.com/your-repo'
        identity.ProductName = 'Pump Controller Simulator'
        identity.ModelName = 'Virtual PLC v1.0'
        identity.MajorMinorRevision = '1.0'
        
        log.info("Starting Modbus TCP Server on port 502...")
        log.info("Pump Status Register: Address 0 (40001)")
        log.info("Pump Temperature Register: Address 1 (40002)")
        
        # Start server in a separate thread
        server_thread = threading.Thread(
            target=StartTcpServer,
            args=(self.context,),
            kwargs={
                'identity': identity,
                'address': ("0.0.0.0", 502),
                'allow_reuse_address': True
            }
        )
        server_thread.daemon = True
        server_thread.start()
        
        # Start simulation thread
        sim_thread = threading.Thread(target=self.simulate_pump)
        sim_thread.daemon = True
        sim_thread.start()
        
        return server_thread
        
    def simulate_pump(self):
        """Simulate pump behavior with changing values"""
        self.running = True
        pump_on = False
        base_temp = 25.0
        
        while self.running:
            try:
                # Toggle pump status every 30 seconds
                current_time = time.time()
                if int(current_time) % 30 == 0:
                    pump_on = not pump_on
                    status = 1 if pump_on else 0
                    self.store.setValues(3, 0, [status])
                    log.info(f"Pump Status Changed: {'ON' if pump_on else 'OFF'}")
                
                # Simulate temperature variation
                if pump_on:
                    # Temperature rises when pump is on
                    temp_variation = random.uniform(0, 5)
                    temperature = base_temp + temp_variation + 5
                else:
                    # Temperature drops when pump is off
                    temp_variation = random.uniform(-2, 2)
                    temperature = base_temp + temp_variation
                
                # Scale temperature (multiply by 10 for integer storage)
                temp_scaled = int(temperature * 10)
                self.store.setValues(3, 1, [temp_scaled])
                
                # Log current values every 10 seconds
                if int(current_time) % 10 == 0:
                    log.info(f"Current Values - Status: {1 if pump_on else 0}, Temperature: {temperature:.1f}°C")
                
                time.sleep(1)
                
            except Exception as e:
                log.error(f"Simulation error: {e}")
                
    def stop(self):
        """Stop the simulation"""
        self.running = False

if __name__ == "__main__":
    simulator = PLCSimulator()
    
    try:
        server_thread = simulator.start_server()
        
        print("\n" + "="*50)
        print("PLC SIMULATOR RUNNING")
        print("="*50)
        print("Modbus TCP Server: localhost:502")
        print("Slave ID: 1")
        print("Registers:")
        print("  - Address 0 (40001): Pump Status (0=OFF, 1=ON)")
        print("  - Address 1 (40002): Pump Temperature (scaled by 10)")
        print("\nPress Ctrl+C to stop...")
        print("="*50)
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down PLC Simulator...")
        simulator.stop()
```

Save this as `modbus_plc_simulator.py` in the `phase-1-plc` folder and run:

```bash
cd phase-1-plc
python modbus_plc_simulator.py
```

### Step 4: Test the Modbus Connection

Create a simple test script to verify the server is working:

```python
# test_modbus_client.py
from pymodbus.client.sync import ModbusTcpClient
import time

def test_modbus_connection():
    # Connect to Modbus server
    client = ModbusTcpClient('127.0.0.1', port=502)
    
    if client.connect():
        print("✅ Connected to Modbus server successfully!")
        
        try:
            # Read holding registers
            result = client.read_holding_registers(0, 2, unit=1)
            
            if not result.isError():
                pump_status = result.registers[0]
                pump_temp_scaled = result.registers[1]
                pump_temp = pump_temp_scaled / 10.0
                
                print(f"📊 Current Values:")
                print(f"   Pump Status: {pump_status} ({'ON' if pump_status else 'OFF'})")
                print(f"   Pump Temperature: {pump_temp}°C")
            else:
                print("❌ Error reading registers:", result)
                
        except Exception as e:
            print(f"❌ Error: {e}")
        finally:
            client.close()
    else:
        print("❌ Failed to connect to Modbus server")

if __name__ == "__main__":
    print("Testing Modbus TCP Connection...")
    test_modbus_connection()
```

### Step 5: Manual Testing and Validation

1. **Start your Modbus server** (ModbusPal or Python script)
2. **Run the test script**: `python test_modbus_client.py`
3. **Expected output**:
   ```
   ✅ Connected to Modbus server successfully!
   📊 Current Values:
      Pump Status: 0 (OFF)
      Pump Temperature: 25.0°C
   ```

4. **Manual value changes** (if using ModbusPal):
   - Change pump status from 0 to 1
   - Change temperature value
   - Re-run test script to see changes

## 🎓 Learning Outcomes

After completing Phase 1, you will understand:

✅ **Industrial Communication**: Role of PLCs in automation systems
✅ **Modbus Protocol**: Master-slave architecture and data models
✅ **TCP/IP Networking**: Industrial Ethernet communications
✅ **Data Types**: Holding registers, coils, discrete inputs
✅ **Simulation**: Creating virtual industrial devices for testing

## 🔧 Troubleshooting

### Common Issues:

1. **Port 502 already in use**
   - Stop any existing Modbus servers
   - Use `netstat -an | findstr :502` to check port usage

2. **Connection refused**
   - Verify server is running
   - Check firewall settings
   - Ensure IP address is correct (127.0.0.1 for local)

3. **Python ModuleNotFoundError**
   - Install required packages: `pip install pymodbus`

4. **Java issues with ModbusPal**
   - Ensure Java 8+ is installed
   - Run as administrator if needed

## 📚 Additional Resources

- [Modbus Protocol Specification](https://modbus.org/docs/Modbus_Application_Protocol_V1_1b3.pdf)
- [PyModbus Documentation](https://pymodbus.readthedocs.io/)
- [Industrial Automation Fundamentals](https://www.automationdirect.com/adc/learning)

## ➡️ Next Steps

Once your PLC simulator is running and tested, proceed to **[Phase 2: Edge Device](../docs/phase-2-edge-device.md)** to create the Python-based edge gateway that will read from this Modbus server and publish data to MQTT.

---

**🎉 Congratulations!** You've successfully set up your industrial data source. Your virtual PLC is now ready to feed data to the smart factory system!
