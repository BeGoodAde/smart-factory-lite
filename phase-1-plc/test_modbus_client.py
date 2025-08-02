# test_modbus_client.py
try:
    # Try newer pymodbus version (3.x+)
    from pymodbus.client import ModbusTcpClient
except ImportError:
    # Fallback to older pymodbus version (2.x)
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
                print(" Error reading registers:", result)
                
        except Exception as e:
            print(f" Error: {e}")
        finally:
            client.close()
    else:
        print(" Failed to connect to Modbus server")

if __name__ == "__main__":
    print("Testing Modbus TCP Connection...")
    test_modbus_connection()
