#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 1: PLC Simulation
Modbus TCP Server for Industrial Device Simulation

This module simulates a PLC (Programmable Logic Controller) with Modbus TCP protocol
for industrial automation scenarios including pump control, temperature monitoring,
and production line status.
"""

import asyncio
import logging
import time
import random
import signal
import sys
import math
from dataclasses import dataclass
from typing import Dict, Any, Optional
from datetime import datetime

# Import with compatibility for pymodbus 3.x
from pymodbus.server import StartTcpServer
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusDeviceContext, ModbusServerContext
# Payload classes and constants have been moved/changed in pymodbus 3.x
try:
    from pymodbus.payload import BinaryPayloadBuilder, BinaryPayloadDecoder
    from pymodbus.constants import Endian
except ImportError:
    # Use struct for basic conversion if payload is not available
    import struct
    BinaryPayloadBuilder = None
    BinaryPayloadDecoder = None
    Endian = None
PYMODBUS_V3 = True
print("Using pymodbus 3.x API")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('plc_simulator.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class PLCRegisters:
    """PLC Register Map for Modbus TCP Communication"""
    
    # Pump Control Registers (40001-40010)
    PUMP_STATUS = 1          # 0=OFF, 1=ON, 2=FAULT
    PUMP_SPEED = 2           # RPM (0-3000)
    PUMP_TEMPERATURE = 3     # Celsius * 10 (e.g., 235 = 23.5°C)
    PUMP_PRESSURE = 4        # Bar * 100 (e.g., 150 = 1.50 bar)
    PUMP_FLOW_RATE = 5       # L/min * 10
    
    # Production Line Registers (40011-40020)
    LINE_STATUS = 11         # 0=STOPPED, 1=RUNNING, 2=PAUSED, 3=ERROR
    PRODUCTION_COUNT = 12    # Total items produced (32-bit)
    PRODUCTION_COUNT_HIGH = 13  # High word of production count
    QUALITY_SCORE = 14       # Quality percentage * 100
    CYCLE_TIME = 15          # Seconds * 10
    
    # Environmental Registers (40021-40030)
    AMBIENT_TEMP = 21        # Celsius * 10
    HUMIDITY = 22            # Percentage * 10
    VIBRATION_X = 23         # mm/s * 100
    VIBRATION_Y = 24         # mm/s * 100
    VIBRATION_Z = 25         # mm/s * 100
    
    # System Registers (40031-40040)
    SYSTEM_STATUS = 31       # Overall system status
    ERROR_CODE = 32          # Current error code (0=no error)
    UPTIME = 33              # Hours since last restart
    MAINTENANCE_DUE = 34     # Days until maintenance
    ENERGY_CONSUMPTION = 35  # kWh * 10

class SmartFactoryPLC:
    """Smart Factory PLC Simulator with Realistic Industrial Data"""
    
    def __init__(self, host: str = "localhost", port: int = 502):
        self.host = host
        self.port = port
        self.running = False
        self.server = None
        self.registers = {}
        
        # Simulation parameters
        self.start_time = time.time()
        self.pump_running = False
        self.production_count = 0
        self.error_simulation = False
        
        logger.info(f"Smart Factory PLC Simulator initialized on {host}:{port}")
    
    def initialize_registers(self) -> ModbusServerContext:
        """Initialize Modbus register data store with realistic factory data"""
        
        # Initialize all registers with default values
        register_values = [0] * 100  # 100 registers starting from address 1
        
        # Set initial realistic values
        register_values[PLCRegisters.PUMP_STATUS - 1] = 0  # Pump OFF
        register_values[PLCRegisters.PUMP_SPEED - 1] = 0
        register_values[PLCRegisters.PUMP_TEMPERATURE - 1] = 220  # 22.0°C
        register_values[PLCRegisters.PUMP_PRESSURE - 1] = 100    # 1.00 bar
        register_values[PLCRegisters.PUMP_FLOW_RATE - 1] = 0
        
        register_values[PLCRegisters.LINE_STATUS - 1] = 0        # Line STOPPED
        register_values[PLCRegisters.PRODUCTION_COUNT - 1] = 0
        register_values[PLCRegisters.QUALITY_SCORE - 1] = 9500   # 95.00%
        register_values[PLCRegisters.CYCLE_TIME - 1] = 450       # 45.0 seconds
        
        register_values[PLCRegisters.AMBIENT_TEMP - 1] = 250     # 25.0°C
        register_values[PLCRegisters.HUMIDITY - 1] = 550         # 55.0%
        register_values[PLCRegisters.VIBRATION_X - 1] = 15       # 0.15 mm/s
        register_values[PLCRegisters.VIBRATION_Y - 1] = 12       # 0.12 mm/s
        register_values[PLCRegisters.VIBRATION_Z - 1] = 8        # 0.08 mm/s
        
        register_values[PLCRegisters.SYSTEM_STATUS - 1] = 1      # System OK
        register_values[PLCRegisters.ERROR_CODE - 1] = 0         # No errors
        register_values[PLCRegisters.MAINTENANCE_DUE - 1] = 30   # 30 days
        register_values[PLCRegisters.ENERGY_CONSUMPTION - 1] = 0
        
        # Create data blocks
        if PYMODBUS_V3:
            # pymodbus 3.x uses ModbusDeviceContext
            store = ModbusDeviceContext(
                di=ModbusSequentialDataBlock(0, [0] * 100),  # Discrete inputs
                co=ModbusSequentialDataBlock(0, [0] * 100),  # Coils
                hr=ModbusSequentialDataBlock(0, register_values),  # Holding registers
                ir=ModbusSequentialDataBlock(0, [0] * 100)   # Input registers
            )
        else:
            # This path should not be reached with current imports
            raise RuntimeError("pymodbus 2.x not supported in this configuration")
        
        context = ModbusServerContext(devices=store, single=True)
        
        # Store reference for updates
        self.context = context
        self.store = store
        
        logger.info("PLC registers initialized with factory default values")
        return context
    
    def simulate_realistic_data(self):
        """Simulate realistic industrial sensor data with variations"""
        
        if not self.store:
            return
        
        current_time = time.time()
        uptime_hours = int((current_time - self.start_time) / 3600)
        
        # Pump simulation
        pump_status = self.store.getValues(3, PLCRegisters.PUMP_STATUS - 1, 1)[0]
        
        if pump_status == 1:  # Pump is running
            # Simulate pump parameters with realistic variations
            base_speed = 1500 + random.randint(-50, 50)
            base_temp = 350 + random.randint(-20, 30)  # Operating temperature
            base_pressure = 250 + random.randint(-10, 15)
            base_flow = 450 + random.randint(-20, 25)
            
            # Add slight drift over time
            drift = int(math.sin(current_time / 300) * 10)  # 5-minute cycle
            
            self.store.setValues(3, PLCRegisters.PUMP_SPEED - 1, [base_speed + drift])
            self.store.setValues(3, PLCRegisters.PUMP_TEMPERATURE - 1, [base_temp + drift])
            self.store.setValues(3, PLCRegisters.PUMP_PRESSURE - 1, [base_pressure + drift//2])
            self.store.setValues(3, PLCRegisters.PUMP_FLOW_RATE - 1, [base_flow + drift])
            
            # Update production if line is running
            line_status = self.store.getValues(3, PLCRegisters.LINE_STATUS - 1, 1)[0]
            if line_status == 1:
                self.production_count += random.randint(0, 2)
                self.store.setValues(3, PLCRegisters.PRODUCTION_COUNT - 1, [self.production_count & 0xFFFF])
                self.store.setValues(3, PLCRegisters.PRODUCTION_COUNT_HIGH - 1, [(self.production_count >> 16) & 0xFFFF])
        
        else:  # Pump is off
            self.store.setValues(3, PLCRegisters.PUMP_SPEED - 1, [0])
            self.store.setValues(3, PLCRegisters.PUMP_FLOW_RATE - 1, [0])
            # Temperature slowly drops to ambient
            current_temp = self.store.getValues(3, PLCRegisters.PUMP_TEMPERATURE - 1, 1)[0]
            if current_temp > 250:  # Cool down to 25°C
                self.store.setValues(3, PLCRegisters.PUMP_TEMPERATURE - 1, [current_temp - 2])
        
        # Environmental simulation
        base_ambient = 250 + int(10 * math.sin(current_time / 1800))  # 30-minute cycle
        base_humidity = 500 + random.randint(-50, 50)
        
        self.store.setValues(3, PLCRegisters.AMBIENT_TEMP - 1, [base_ambient])
        self.store.setValues(3, PLCRegisters.HUMIDITY - 1, [base_humidity])
        
        # Vibration simulation (normal operation: low values, fault: high values)
        if not self.error_simulation:
            vib_x = random.randint(5, 20)
            vib_y = random.randint(5, 18)
            vib_z = random.randint(3, 15)
        else:
            vib_x = random.randint(50, 100)  # High vibration indicates fault
            vib_y = random.randint(45, 95)
            vib_z = random.randint(40, 85)
        
        self.store.setValues(3, PLCRegisters.VIBRATION_X - 1, [vib_x])
        self.store.setValues(3, PLCRegisters.VIBRATION_Y - 1, [vib_y])
        self.store.setValues(3, PLCRegisters.VIBRATION_Z - 1, [vib_z])
        
        # System status and maintenance
        self.store.setValues(3, PLCRegisters.UPTIME - 1, [uptime_hours])
        
        # Energy consumption (cumulative)
        if pump_status == 1:
            current_energy = self.store.getValues(3, PLCRegisters.ENERGY_CONSUMPTION - 1, 1)[0]
            self.store.setValues(3, PLCRegisters.ENERGY_CONSUMPTION - 1, [current_energy + 1])
        
        # Quality score with realistic variation
        base_quality = 9500 + random.randint(-100, 50)
        if self.error_simulation:
            base_quality -= 500  # Quality drops during faults
        
        self.store.setValues(3, PLCRegisters.QUALITY_SCORE - 1, [max(8000, base_quality)])
    
    def start_pump(self):
        """Start the pump operation"""
        self.store.setValues(3, PLCRegisters.PUMP_STATUS - 1, [1])
        self.store.setValues(3, PLCRegisters.LINE_STATUS - 1, [1])
        logger.info("Pump started - Production line running")
    
    def stop_pump(self):
        """Stop the pump operation"""
        self.store.setValues(3, PLCRegisters.PUMP_STATUS - 1, [0])
        self.store.setValues(3, PLCRegisters.LINE_STATUS - 1, [0])
        logger.info("Pump stopped - Production line stopped")
    
    def simulate_fault(self):
        """Simulate a system fault"""
        self.error_simulation = True
        self.store.setValues(3, PLCRegisters.PUMP_STATUS - 1, [2])  # Fault status
        self.store.setValues(3, PLCRegisters.LINE_STATUS - 1, [3])  # Error status
        self.store.setValues(3, PLCRegisters.ERROR_CODE - 1, [101])  # Fault code
        self.store.setValues(3, PLCRegisters.SYSTEM_STATUS - 1, [2])  # System fault
        logger.warning("FAULT SIMULATION: System fault injected")
    
    def clear_fault(self):
        """Clear the simulated fault"""
        self.error_simulation = False
        self.store.setValues(3, PLCRegisters.ERROR_CODE - 1, [0])
        self.store.setValues(3, PLCRegisters.SYSTEM_STATUS - 1, [1])
        logger.info("Fault cleared - System restored to normal operation")
    
    async def run_simulation_loop(self):
        """Continuous simulation loop"""
        logger.info("Starting PLC simulation loop")
        
        while self.running:
            try:
                self.simulate_realistic_data()
                await asyncio.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                logger.error(f"Error in simulation loop: {e}")
                await asyncio.sleep(5)
    
    def setup_device_identity(self):
        """Setup device identification for Modbus client queries"""
        # Device identification is not needed for basic pymodbus 3.x operation
        # The server will work without this feature
        logger.info("Device identification setup skipped for pymodbus 3.x compatibility")
        return None
    
    def start_server(self):
        """Start the Modbus TCP server"""
        try:
            logger.info(f"Starting Smart Factory PLC Simulator on {self.host}:{self.port}")
            
            # Initialize data store
            context = self.initialize_registers()
            identity = self.setup_device_identity()
            
            self.running = True
            
            # Start simulation loop in background
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Start simulation task
            loop.create_task(self.run_simulation_loop())
            
            # Start Modbus server
            if PYMODBUS_V3:
                StartTcpServer(
                    context=context,
                    address=(self.host, self.port)
                )
            else:
                StartTcpServer(
                    context,
                    identity=identity,
                    address=(self.host, self.port),
                    allow_reuse_address=True
                )
            
        except Exception as e:
            logger.error(f"Failed to start PLC server: {e}")
            raise
    
    def stop_server(self):
        """Stop the PLC server"""
        self.running = False
        logger.info("PLC server stopped")

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    logger.info("Shutdown signal received. Stopping PLC simulator...")
    sys.exit(0)

def main():
    """Main entry point for PLC simulator"""
    
    # Import math here to avoid issues if imported at top
    import math
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and start PLC simulator
    plc = SmartFactoryPLC(host="0.0.0.0", port=502)
    
    try:
        logger.info("="*60)
        logger.info("SMART FACTORY LITE - PLC SIMULATOR")
        logger.info("="*60)
        logger.info("Modbus TCP Server starting...")
        logger.info(f"Server: {plc.host}:{plc.port}")
        logger.info("Register Map:")
        logger.info("  Pump Status: 40001 (0=OFF, 1=ON, 2=FAULT)")
        logger.info("  Pump Speed: 40002 (RPM)")
        logger.info("  Temperature: 40003 (°C * 10)")
        logger.info("  Pressure: 40004 (bar * 100)")
        logger.info("  Flow Rate: 40005 (L/min * 10)")
        logger.info("  Line Status: 40011 (0=STOPPED, 1=RUNNING)")
        logger.info("  Production Count: 40012-40013 (32-bit)")
        logger.info("  Quality Score: 40014 (% * 100)")
        logger.info("")
        logger.info("Use Ctrl+C to stop the simulator")
        logger.info("="*60)
        
        plc.start_server()
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"PLC simulator error: {e}")
    finally:
        plc.stop_server()
        logger.info("Smart Factory PLC Simulator shut down")

if __name__ == "__main__":
    main()