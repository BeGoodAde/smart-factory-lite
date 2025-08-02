#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 1: PLC Test Client
Modbus TCP Client for Testing PLC Communication

This module tests the PLC simulator by reading and writing Modbus registers.
"""

import time
import logging
from pymodbus.client.sync import ModbusTcpClient
from pymodbus.exceptions import ModbusException

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PLCTestClient:
    """Test client for PLC Modbus communication"""
    
    def __init__(self, host: str = "localhost", port: int = 502):
        self.host = host
        self.port = port
        self.client = None
    
    def connect(self) -> bool:
        """Connect to PLC"""
        try:
            self.client = ModbusTcpClient(self.host, port=self.port)
            if self.client.connect():
                logger.info(f"✅ Connected to PLC at {self.host}:{self.port}")
                return True
            else:
                logger.error(f"❌ Failed to connect to PLC at {self.host}:{self.port}")
                return False
        except Exception as e:
            logger.error(f"❌ Connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from PLC"""
        if self.client:
            self.client.close()
            logger.info("🔌 Disconnected from PLC")
    
    def read_holding_register(self, address: int, count: int = 1) -> list:
        """Read holding register(s)"""
        try:
            result = self.client.read_holding_registers(address, count)
            if result.isError():
                logger.error(f"❌ Error reading holding register {address}: {result}")
                return None
            return result.registers
        except Exception as e:
            logger.error(f"❌ Exception reading holding register {address}: {e}")
            return None
    
    def write_holding_register(self, address: int, value: int) -> bool:
        """Write holding register"""
        try:
            result = self.client.write_register(address, value)
            if result.isError():
                logger.error(f"❌ Error writing holding register {address}: {result}")
                return False
            logger.info(f"✅ Written {value} to holding register {address}")
            return True
        except Exception as e:
            logger.error(f"❌ Exception writing holding register {address}: {e}")
            return False
    
    def read_input_register(self, address: int, count: int = 1) -> list:
        """Read input register(s)"""
        try:
            result = self.client.read_input_registers(address, count)
            if result.isError():
                logger.error(f"❌ Error reading input register {address}: {result}")
                return None
            return result.registers
        except Exception as e:
            logger.error(f"❌ Exception reading input register {address}: {e}")
            return None
    
    def test_pump_control(self):
        """Test pump control operations"""
        logger.info("🔧 Testing Pump Control...")
        
        # Test Pump 1
        logger.info("Testing Pump 1:")
        
        # Turn on pump 1
        if self.write_holding_register(0, 1):  # pump_1_status = ON
            time.sleep(0.1)
            if self.write_holding_register(1, 75):  # pump_1_speed = 75%
                logger.info("✅ Pump 1 started at 75% speed")
        
        time.sleep(2)
        
        # Read pump 1 temperature and pressure
        temp = self.read_input_register(10)  # pump_1_temp
        pressure = self.read_input_register(11)  # pump_1_pressure
        
        if temp and pressure:
            logger.info(f"📊 Pump 1 - Temperature: {temp[0]/10:.1f}°C, Pressure: {pressure[0]/100:.2f} bar")
        
        # Test Pump 2
        logger.info("Testing Pump 2:")
        
        # Turn on pump 2
        if self.write_holding_register(2, 1):  # pump_2_status = ON
            time.sleep(0.1)
            if self.write_holding_register(3, 50):  # pump_2_speed = 50%
                logger.info("✅ Pump 2 started at 50% speed")
        
        time.sleep(2)
        
        # Read system data
        flow_rate = self.read_input_register(15)  # flow_rate
        power = self.read_input_register(16)  # power_consumption
        
        if flow_rate and power:
            logger.info(f"📊 System - Flow Rate: {flow_rate[0]/10:.1f} L/min, Power: {power[0]} W")
        
        # Turn off pumps
        self.write_holding_register(0, 0)  # pump_1_status = OFF
        self.write_holding_register(2, 0)  # pump_2_status = OFF
        logger.info("🛑 Pumps stopped")
    
    def test_system_monitoring(self):
        """Test system monitoring"""
        logger.info("📊 Testing System Monitoring...")
        
        # Read all sensor data
        sensors = {
            'System Temperature': (14, 10),  # address, scale
            'Flow Rate': (15, 10),
            'Power Consumption': (16, 1),
            'Alarm Status': (17, 1),
        }
        
        for sensor_name, (address, scale) in sensors.items():
            value = self.read_input_register(address)
            if value:
                actual_value = value[0] / scale
                logger.info(f"📈 {sensor_name}: {actual_value:.1f}")
    
    def continuous_monitoring(self, duration: int = 30):
        """Continuous monitoring for specified duration"""
        logger.info(f"🔄 Starting continuous monitoring for {duration} seconds...")
        
        start_time = time.time()
        while time.time() - start_time < duration:
            # Read key parameters
            pump1_status = self.read_holding_register(0)
            pump1_speed = self.read_holding_register(1)
            system_temp = self.read_input_register(14)
            flow_rate = self.read_input_register(15)
            alarms = self.read_input_register(17)
            
            if all([pump1_status, pump1_speed, system_temp, flow_rate, alarms]):
                logger.info(
                    f"📊 Pump1: {'ON' if pump1_status[0] else 'OFF'} "
                    f"({pump1_speed[0]}%), "
                    f"Temp: {system_temp[0]/10:.1f}°C, "
                    f"Flow: {flow_rate[0]/10:.1f} L/min, "
                    f"Alarms: {alarms[0]:04b}"
                )
            
            time.sleep(5)  # Update every 5 seconds

def main():
    """Main test function"""
    print("🏭 Smart Factory Lite - PLC Test Client")
    print("=" * 50)
    
    client = PLCTestClient()
    
    try:
        if not client.connect():
            print("❌ Cannot connect to PLC. Make sure PLC simulator is running.")
            return
        
        # Run tests
        client.test_system_monitoring()
        print()
        
        client.test_pump_control()
        print()
        
        # Ask user for continuous monitoring
        response = input("🔄 Run continuous monitoring? (y/n): ").lower()
        if response == 'y':
            client.continuous_monitoring(30)
        
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"❌ Test error: {e}")
    finally:
        client.disconnect()

if __name__ == "__main__":
    main()
