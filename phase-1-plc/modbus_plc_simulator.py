# modbus_plc_simulator.py
try:
    # Try newer pymodbus version (3.x+)
    from pymodbus.server import StartTcpServer
    from pymodbus.device import ModbusDeviceIdentification
    from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext
except ImportError:
    # Fallback to older pymodbus version (2.x)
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
