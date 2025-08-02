#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 1: PLC Simulation
Modbus TCP Server for Industrial Device Simulation

This module simulates a Programmable Logic Controller (PLC) using Modbus TCP protocol.
It simulates industrial equipment like pumps, sensors, and control systems.
"""

import asyncio
import logging
import random
import time
from typing import Dict, Any
from dataclasses import dataclass
from pymodbus.server.async_io import StartTcpServer
from pymodbus.device import ModbusDeviceIdentification
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PLCDevice:
    """Represents a simulated PLC device"""
    device_id: int
    name: str
    device_type: str
    status: bool = True
    temperature: float = 25.0
    pressure: float = 1.0
    speed: float = 0.0

class SmartFactoryPLC:
    """Smart Factory PLC Simulator with Modbus TCP"""
    
    def __init__(self, host: str = "localhost", port: int = 502):
        self.host = host
        self.port = port
        self.devices = self._initialize_devices()
        self.server_context = None
        self.running = False
        
        # Modbus register mapping
        self.register_map = {
            # Holding Registers (Read/Write)
            'pump_1_status': 0,      # 0 = OFF, 1 = ON
            'pump_1_speed': 1,       # Speed percentage (0-100)
            'pump_2_status': 2,
            'pump_2_speed': 3,
            'system_mode': 4,        # 0 = Manual, 1 = Auto
            'alarm_reset': 5,        # Write 1 to reset alarms
            
            # Input Registers (Read Only)
            'pump_1_temp': 10,       # Temperature in Celsius * 10
            'pump_1_pressure': 11,   # Pressure in bar * 100
            'pump_2_temp': 12,
            'pump_2_pressure': 13,
            'system_temp': 14,
            'flow_rate': 15,         # Flow rate in L/min * 10
            'power_consumption': 16, # Power in watts
            'alarm_status': 17,      # Bit field for alarms
        }
    
    def _initialize_devices(self) -> Dict[str, PLCDevice]:
        """Initialize simulated industrial devices"""
        devices = {
            'pump_1': PLCDevice(1, "Main Pump", "centrifugal_pump"),
            'pump_2': PLCDevice(2, "Backup Pump", "centrifugal_pump"),
            'temperature_sensor': PLCDevice(3, "System Temperature", "sensor"),
            'pressure_sensor': PLCDevice(4, "System Pressure", "sensor"),
            'flow_meter': PLCDevice(5, "Flow Meter", "sensor"),
        }
        return devices
    
    def _create_datastore(self):
        """Create Modbus datastore with initial values"""
        # Initialize holding registers (Read/Write)
        holding_registers = ModbusSequentialDataBlock(0, [0] * 100)
        
        # Initialize input registers (Read Only)
        input_registers = ModbusSequentialDataBlock(0, [0] * 100)
        
        # Set initial values
        holding_registers.setValues(self.register_map['pump_1_status'], [0])  # Pump OFF
        holding_registers.setValues(self.register_map['pump_2_status'], [0])  # Pump OFF
        holding_registers.setValues(self.register_map['system_mode'], [1])    # Auto mode
        
        # Create slave context
        slave_context = ModbusSlaveContext(
            di=None,  # Discrete Inputs
            co=None,  # Coils
            hr=holding_registers,  # Holding Registers
            ir=input_registers     # Input Registers
        )
        
        # Create server context
        self.server_context = ModbusServerContext(slaves=slave_context, single=True)
        return self.server_context
    
    def _simulate_sensor_data(self):
        """Simulate realistic sensor data"""
        current_time = time.time()
        
        # Simulate temperature fluctuations
        base_temp = 25.0
        temp_variation = 5.0 * random.random() - 2.5  # ±2.5°C variation
        system_temp = base_temp + temp_variation
        
        # Simulate pump temperatures (higher when running)
        pump_1_running = self.server_context[0].getValues(3, self.register_map['pump_1_status'], 1)[0]
        pump_2_running = self.server_context[0].getValues(3, self.register_map['pump_2_status'], 1)[0]
        
        pump_1_temp = system_temp + (15 if pump_1_running else 0) + random.uniform(-1, 1)
        pump_2_temp = system_temp + (15 if pump_2_running else 0) + random.uniform(-1, 1)
        
        # Simulate pressure based on pump operation
        base_pressure = 1.0  # 1 bar
        pump_1_speed = self.server_context[0].getValues(3, self.register_map['pump_1_speed'], 1)[0]
        pump_2_speed = self.server_context[0].getValues(3, self.register_map['pump_2_speed'], 1)[0]
        
        pressure_boost = (pump_1_speed + pump_2_speed) / 100.0 * 2.0  # Up to 2 bar boost
        system_pressure = base_pressure + pressure_boost + random.uniform(-0.1, 0.1)
        
        # Calculate flow rate
        flow_rate = (pump_1_speed + pump_2_speed) / 2.0 * 1.5  # Max 150 L/min
        flow_rate += random.uniform(-5, 5)  # Add noise
        flow_rate = max(0, flow_rate)  # Can't be negative
        
        # Calculate power consumption
        power_consumption = (pump_1_speed * 5 + pump_2_speed * 5) + 50  # Base 50W + pump power
        power_consumption += random.uniform(-10, 10)  # Add noise
        
        # Update input registers (multiply by scale factors for integer storage)
        updates = {
            self.register_map['pump_1_temp']: int(pump_1_temp * 10),
            self.register_map['pump_2_temp']: int(pump_2_temp * 10),
            self.register_map['system_temp']: int(system_temp * 10),
            self.register_map['pump_1_pressure']: int(system_pressure * 100),
            self.register_map['pump_2_pressure']: int(system_pressure * 100),
            self.register_map['flow_rate']: int(flow_rate * 10),
            self.register_map['power_consumption']: int(power_consumption),
        }
        
        # Write to input registers
        for register, value in updates.items():
            self.server_context[0].setValues(4, register, [value])
        
        # Simulate alarms
        alarm_status = 0
        if pump_1_temp > 60:  # High temperature alarm
            alarm_status |= 0x01
        if pump_2_temp > 60:
            alarm_status |= 0x02
        if system_pressure > 4.0:  # High pressure alarm
            alarm_status |= 0x04
        if flow_rate < 10 and (pump_1_running or pump_2_running):  # Low flow alarm
            alarm_status |= 0x08
        
        self.server_context[0].setValues(4, self.register_map['alarm_status'], [alarm_status])
    
    async def _update_simulation(self):
        """Continuously update simulation data"""
        while self.running:
            try:
                self._simulate_sensor_data()
                await asyncio.sleep(1.0)  # Update every second
            except Exception as e:
                logger.error(f"Error in simulation update: {e}")
                await asyncio.sleep(1.0)
    
    def _setup_device_identification(self):
        """Setup Modbus device identification"""
        identity = ModbusDeviceIdentification()
        identity.VendorName = 'Smart Factory Lite'
        identity.ProductCode = 'SFL-PLC-001'
        identity.VendorUrl = 'https://github.com/BeGoodAde/Smart-Factory-Lite'
        identity.ProductName = 'Industrial PLC Simulator'
        identity.ModelName = 'Smart Factory PLC'
        identity.MajorMinorRevision = '1.0.0'
        return identity
    
    async def start_server(self):
        """Start the Modbus TCP server"""
        logger.info("🏭 Starting Smart Factory PLC Simulator...")
        
        # Create datastore
        context = self._create_datastore()
        identity = self._setup_device_identification()
        
        self.running = True
        
        # Start simulation task
        simulation_task = asyncio.create_task(self._update_simulation())
        
        logger.info(f"🔧 PLC Server starting on {self.host}:{self.port}")
        logger.info("📊 Available Modbus Registers:")
        logger.info("   Holding Registers (Read/Write):")
        for name, addr in self.register_map.items():
            if addr < 10:
                logger.info(f"     {addr:2d}: {name}")
        logger.info("   Input Registers (Read Only):")
        for name, addr in self.register_map.items():
            if addr >= 10:
                logger.info(f"     {addr:2d}: {name}")
        
        logger.info("✅ Smart Factory PLC Simulator Ready!")
        logger.info("🌐 Connect via Modbus TCP to localhost:502")
        
        try:
            # Start Modbus server
            await StartTcpServer(
                context=context,
                identity=identity,
                address=(self.host, self.port)
            )
        except KeyboardInterrupt:
            logger.info("🛑 Shutting down PLC Simulator...")
            self.running = False
            simulation_task.cancel()
        except Exception as e:
            logger.error(f"❌ Server error: {e}")
            self.running = False
            simulation_task.cancel()

def main():
    """Main entry point"""
    print("🏭 Smart Factory Lite - PLC Simulator")
    print("=" * 50)
    
    # Create and start PLC simulator
    plc = SmartFactoryPLC()
    
    try:
        asyncio.run(plc.start_server())
    except KeyboardInterrupt:
        print("\n🛑 PLC Simulator stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
