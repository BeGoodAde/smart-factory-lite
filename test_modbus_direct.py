#!/usr/bin/env python3
"""
Simple Modbus Test - Direct Connection Test
"""

from pymodbus.client import ModbusTcpClient
import time

def test_modbus_direct():
    """Test Modbus connection directly"""
    
    print("🔍 Direct Modbus Connection Test")
    print("=" * 40)
    
    try:
        # Connect to PLC
        client = ModbusTcpClient('localhost', port=502)
        connection = client.connect()
        
        if not connection:
            print("❌ Failed to connect")
            return False
        
        print("✅ Connected successfully")
        
        # Try different device IDs and register addresses
        for device_id in [0, 1, 2]:
            print(f"\n📡 Testing Device ID: {device_id}")
            
            # Test reading different addresses
            for addr in [0, 1, 40000, 40001]:
                try:
                    result = client.read_holding_registers(addr, count=1, device_id=device_id)
                    print(f"  Address {addr}: {result}")
                    
                    if not result.isError():
                        print(f"  ✅ Success! Value: {result.registers[0]}")
                        return True
                except Exception as e:
                    print(f"  ❌ Error at address {addr}: {e}")
        
        # Try without device_id
        print(f"\n📡 Testing without device_id:")
        for addr in [0, 1, 40000, 40001]:
            try:
                result = client.read_holding_registers(addr, count=1)
                print(f"  Address {addr}: {result}")
                
                if not result.isError():
                    print(f"  ✅ Success! Value: {result.registers[0]}")
                    return True
            except Exception as e:
                print(f"  ❌ Error at address {addr}: {e}")
        
        client.close()
        return False
        
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return False

if __name__ == "__main__":
    test_modbus_direct()
