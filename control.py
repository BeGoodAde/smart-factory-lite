#!/usr/bin/env python3
"""
Smart Factory Lite - Master Control Script
==========================================

This script provides a unified interface to start, stop, and monitor
all components of the Smart Factory Lite system.

Usage:
    python control.py start     # Start all components
    python control.py stop      # Stop all components  
    python control.py status    # Check status of all components
    python control.py test      # Run system tests
    python control.py logs      # Show logs from all components
"""

import subprocess
import sys
import os
import time
import json
import threading
from pathlib import Path
import signal
import psutil

class SmartFactoryController:
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.components = {
            'plc_simulator': {
                'name': 'PLC Simulator',
                'script': 'phase-1-plc/modbus_plc_simulator.py',
                'port': 502,
                'process': None
            },
            'edge_gateway': {
                'name': 'Edge Gateway',
                'script': 'phase-2-edge/edge_gateway.py',
                'port': None,
                'process': None
            },
            'mcp_server': {
                'name': 'MCP Server', 
                'script': 'phase-3-mcp/mcp_contextualizer.py',
                'port': 5000,
                'process': None
            }
        }
        
        self.running = True
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        print("\n Shutdown signal received, stopping all components...")
        self.stop_all()
        self.running = False
        sys.exit(0)
    
    def check_port(self, port):
        """Check if a port is in use"""
        if port is None:
            return False
            
        for conn in psutil.net_connections():
            if conn.laddr.port == port:
                return True
        return False
    
    def start_component(self, component_key):
        """Start a single component"""
        component = self.components[component_key]
        script_path = self.base_dir / component['script']
        
        if not script_path.exists():
            print(f" {component['name']}: Script not found at {script_path}")
            return False
        
        # Check if port is already in use
        if component['port'] and self.check_port(component['port']):
            print(f" {component['name']}: Port {component['port']} already in use")
            return False
        
        try:
            print(f"🚀 Starting {component['name']}...")
            
            # Start the process
            process = subprocess.Popen(
                [sys.executable, str(script_path)],
                cwd=script_path.parent,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
            
            component['process'] = process
            
            # Give it a moment to start
            time.sleep(2)
            
            # Check if process is still running
            if process.poll() is None:
                print(f" {component['name']}: Started successfully (PID: {process.pid})")
                return True
            else:
                stdout, stderr = process.communicate()
                print(f" {component['name']}: Failed to start")
                if stderr:
                    print(f"   Error: {stderr.strip()}")
                return False
                
        except Exception as e:
            print(f" {component['name']}: Error starting - {e}")
            return False
    
    def stop_component(self, component_key):
        """Stop a single component"""
        component = self.components[component_key]
        
        if component['process'] is None:
            print(f" {component['name']}: Not running")
            return True
        
        try:
            print(f" Stopping {component['name']}...")
            
            # Try graceful shutdown first
            component['process'].terminate()
            
            # Wait for graceful shutdown
            try:
                component['process'].wait(timeout=5)
                print(f" {component['name']}: Stopped gracefully")
            except subprocess.TimeoutExpired:
                # Force kill if needed
                component['process'].kill()
                component['process'].wait()
                print(f"⚠️ {component['name']}: Force stopped")
            
            component['process'] = None
            return True
            
        except Exception as e:
            print(f" {component['name']}: Error stopping - {e}")
            return False
    
    def get_component_status(self, component_key):
        """Get status of a single component"""
        component = self.components[component_key]
        
        if component['process'] is None:
            return "STOPPED"
        
        if component['process'].poll() is None:
            return "RUNNING"
        else:
            return "CRASHED"
    
    def start_all(self):
        """Start all components in the correct order"""
        print(" Starting Smart Factory Lite System")
        print("=" * 50)
        
        # Start in dependency order
        start_order = ['plc_simulator', 'edge_gateway', 'mcp_server']
        
        success_count = 0
        for component_key in start_order:
            if self.start_component(component_key):
                success_count += 1
            time.sleep(3)  # Wait between starts
        
        print(f"\n Startup Summary: {success_count}/{len(start_order)} components started")
        
        if success_count == len(start_order):
            print(" All components started successfully!")
            self.show_status()
            self.show_endpoints()
        else:
            print(" Some components failed to start. Check logs for details.")
    
    def stop_all(self):
        """Stop all components"""
        print(" Stopping Smart Factory Lite System")
        print("=" * 50)
        
        # Stop in reverse order
        stop_order = ['mcp_server', 'edge_gateway', 'plc_simulator']
        
        for component_key in stop_order:
            self.stop_component(component_key)
            time.sleep(1)
        
        print(" All components stopped")
    
    def show_status(self):
        """Show status of all components"""
        print("\n SYSTEM STATUS")
        print("=" * 50)
        
        for component_key, component in self.components.items():
            status = self.get_component_status(component_key)
            port_info = f" (Port: {component['port']})" if component['port'] else ""
            
            status_icon = {
                'RUNNING': '🟢',
                'STOPPED': '🔴', 
                'CRASHED': '🟡'
            }.get(status, '❓')
            
            print(f"{status_icon} {component['name']:<15} {status}{port_info}")
    
    def show_endpoints(self):
        """Show available endpoints and interfaces"""
        print("\n AVAILABLE INTERFACES")
        print("=" * 50)
        
        endpoints = [
            ("PLC Simulator", "modbus://127.0.0.1:502", "Modbus TCP"),
            ("MQTT Broker", "mqtt://127.0.0.1:1883", "MQTT Messages"),
            ("MCP Server", "http://127.0.0.1:5000/mcp/status", "REST API"),
            ("Current Data", "http://127.0.0.1:5000/mcp/current", "Live Data"),
            ("Insights", "http://127.0.0.1:5000/mcp/insights", "AI Context")
        ]
        
        for name, url, protocol in endpoints:
            print(f" {name:<15} {url:<35} ({protocol})")
    
    def run_tests(self):
        """Run system tests"""
        print(" Running System Tests")
        print("=" * 50)
        
        # Run setup test
        test_script = self.base_dir / "test_setup.py"
        if test_script.exists():
            try:
                result = subprocess.run(
                    [sys.executable, str(test_script)],
                    capture_output=True,
                    text=True
                )
                print(result.stdout)
                if result.stderr:
                    print(result.stderr)
            except Exception as e:
                print(f" Test error: {e}")
        else:
            print(" Test script not found")
    
    def show_logs(self):
        """Show logs from running components"""
        print(" COMPONENT LOGS")
        print("=" * 50)
        
        for component_key, component in self.components.items():
            if component['process'] and component['process'].poll() is None:
                print(f"\n--- {component['name']} ---")
                
                try:
                    # Read recent output
                    stdout_data = component['process'].stdout.read()
                    if stdout_data:
                        print(stdout_data)
                    else:
                        print("No recent output")
                except Exception as e:
                    print(f"Error reading logs: {e}")
    
    def monitor(self):
        """Monitor system and restart crashed components"""
        print(" Starting System Monitor")
        print("Press Ctrl+C to stop monitoring\n")
        
        try:
            while self.running:
                crashed_components = []
                
                for component_key, component in self.components.items():
                    status = self.get_component_status(component_key)
                    if status == "CRASHED":
                        crashed_components.append(component_key)
                
                if crashed_components:
                    print(f" Detected crashed components: {crashed_components}")
                    for component_key in crashed_components:
                        print(f"🔄 Restarting {self.components[component_key]['name']}...")
                        self.start_component(component_key)
                
                time.sleep(10)  # Check every 10 seconds
                
        except KeyboardInterrupt:
            print("\n🛑 Monitoring stopped")

def main():
    controller = SmartFactoryController()
    
    if len(sys.argv) < 2:
        print("Smart Factory Lite - Control Script")
        print("=" * 40)
        print("Usage:")
        print("  python control.py start     - Start all components")
        print("  python control.py stop      - Stop all components")
        print("  python control.py restart   - Restart all components")
        print("  python control.py status    - Show component status")
        print("  python control.py test      - Run system tests")
        print("  python control.py logs      - Show component logs")
        print("  python control.py monitor   - Monitor and auto-restart")
        print("  python control.py endpoints - Show available interfaces")
        return
    
    command = sys.argv[1].lower()
    
    if command == "start":
        controller.start_all()
    elif command == "stop":
        controller.stop_all()
    elif command == "restart":
        controller.stop_all()
        time.sleep(2)
        controller.start_all()
    elif command == "status":
        controller.show_status()
    elif command == "test":
        controller.run_tests()
    elif command == "logs":
        controller.show_logs()
    elif command == "monitor":
        controller.start_all()
        controller.monitor()
    elif command == "endpoints":
        controller.show_endpoints()
    else:
        print(f" Unknown command: {command}")
        print("Use 'python control.py' for usage information")

if __name__ == "__main__":
    main()
