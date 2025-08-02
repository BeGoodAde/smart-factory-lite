#!/usr/bin/env python3
"""
Smart Factory Lite IoT Automation Platform
Complete Setup and Dependency Installer

This script sets up the complete IoT automation platform with all dependencies.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a shell command with error handling"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    print("🐍 Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor} is not compatible. Need Python 3.8+")
        return False

def install_dependencies():
    """Install all project dependencies"""
    print("\n📦 Installing Smart Factory Lite IoT Automation Dependencies...")
    
    # Main requirements
    success = run_command(
        "pip install -r requirements.txt",
        "Installing main platform dependencies"
    )
    
    if not success:
        return False
    
    # Component-specific requirements
    components = [
        ("phase-1-plc", "PLC Simulation dependencies"),
        ("phase-2-edge", "Edge Gateway dependencies"), 
        ("phase-3-mcp", "MCP Server dependencies")
    ]
    
    for component, description in components:
        req_file = Path(component) / "requirements.txt"
        if req_file.exists():
            success = run_command(
                f"pip install -r {req_file}",
                f"Installing {description}"
            )
            if not success:
                print(f"⚠️ Warning: Failed to install {description}")
    
    return True

def check_docker():
    """Check if Docker is available"""
    print("\n🐳 Checking Docker availability...")
    try:
        result = subprocess.run("docker --version", shell=True, 
                              capture_output=True, text=True, check=True)
        print(f"✅ Docker is available: {result.stdout.strip()}")
        
        result = subprocess.run("docker-compose --version", shell=True,
                              capture_output=True, text=True, check=True)
        print(f"✅ Docker Compose is available: {result.stdout.strip()}")
        return True
    except subprocess.CalledProcessError:
        print("⚠️ Docker is not available. Install Docker for containerized deployment.")
        return False

def setup_project_structure():
    """Ensure project structure is correct"""
    print("\n📁 Verifying project structure...")
    
    required_dirs = [
        "phase-1-plc",
        "phase-2-edge", 
        "phase-3-mcp",
        "docker",
        "docs",
        ".github/workflows"
    ]
    
    for directory in required_dirs:
        if Path(directory).exists():
            print(f"✅ {directory}/ exists")
        else:
            print(f"❌ {directory}/ missing")
            return False
    
    required_files = [
        "README.md",
        "requirements.txt",
        "docker-compose.yml",
        "LICENSE"
    ]
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path} exists")
        else:
            print(f"❌ {file_path} missing")
            return False
    
    return True

def create_startup_script():
    """Create startup scripts for easy platform launch"""
    print("\n🚀 Creating startup scripts...")
    
    # Windows batch script
    batch_script = """@echo off
echo =====================================================
echo SMART FACTORY LITE IoT AUTOMATION PLATFORM
echo =====================================================
echo.
echo Starting complete IoT automation platform...
echo.
echo Components:
echo - PLC Simulator (Modbus TCP) - Port 502
echo - Edge Gateway (MQTT) - Connects to broker
echo - MCP Server (AI Integration) - Port 8000
echo - MQTT Broker - Port 1883
echo.
echo Starting with Docker Compose...
docker-compose up --build
echo.
echo Platform stopped.
pause
"""
    
    with open("start_platform.bat", "w") as f:
        f.write(batch_script)
    
    # Unix shell script
    shell_script = """#!/bin/bash
echo "====================================================="
echo "SMART FACTORY LITE IoT AUTOMATION PLATFORM"
echo "====================================================="
echo
echo "Starting complete IoT automation platform..."
echo
echo "Components:"
echo "- PLC Simulator (Modbus TCP) - Port 502"
echo "- Edge Gateway (MQTT) - Connects to broker"
echo "- MCP Server (AI Integration) - Port 8000"
echo "- MQTT Broker - Port 1883"
echo
echo "Starting with Docker Compose..."
docker-compose up --build
echo
echo "Platform stopped."
"""
    
    with open("start_platform.sh", "w") as f:
        f.write(shell_script)
    
    # Make shell script executable
    if os.name != 'nt':
        os.chmod("start_platform.sh", 0o755)
    
    print("✅ Startup scripts created")
    print("   - Windows: start_platform.bat")
    print("   - Unix/Linux/macOS: start_platform.sh")

def main():
    """Main setup function"""
    print("="*60)
    print("SMART FACTORY LITE IoT AUTOMATION PLATFORM")
    print("Complete Setup and Dependency Installer")
    print("="*60)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Verify project structure
    if not setup_project_structure():
        print("\n❌ Project structure is incomplete!")
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("\n❌ Failed to install dependencies!")
        sys.exit(1)
    
    # Check Docker
    docker_available = check_docker()
    
    # Create startup scripts
    create_startup_script()
    
    # Final summary
    print("\n" + "="*60)
    print("✅ SMART FACTORY LITE IoT AUTOMATION SETUP COMPLETE!")
    print("="*60)
    print()
    print("🎯 Platform Components Ready:")
    print("   - PLC Simulator with Modbus TCP")
    print("   - Edge Gateway with MQTT integration")
    print("   - MCP Server with AI integration APIs")
    print("   - Complete Docker orchestration")
    print()
    print("🚀 Quick Start Options:")
    print()
    if docker_available:
        print("   Option 1 - Docker (Recommended):")
        print("   docker-compose up --build")
        print("   or run: start_platform.bat (Windows) / ./start_platform.sh (Unix)")
        print()
    
    print("   Option 2 - Manual Start:")
    print("   Terminal 1: cd phase-1-plc && python modbus_plc_simulator.py")
    print("   Terminal 2: cd phase-2-edge && python edge_gateway.py")
    print("   Terminal 3: cd phase-3-mcp && python mcp_server.py")
    print()
    print("📊 Access Points:")
    print("   - MCP Server API: http://localhost:8000")
    print("   - API Documentation: http://localhost:8000/docs")
    print("   - MQTT Broker: localhost:1883")
    print("   - Modbus PLC: localhost:502")
    print()
    print("📚 Documentation:")
    print("   - README.md - Complete platform overview")
    print("   - SETUP.md - Detailed setup instructions")
    print("   - docs/ - Component-specific documentation")
    print()
    print("🎉 Your Smart Factory Lite IoT Automation Platform is ready!")
    print("="*60)

if __name__ == "__main__":
    main()
