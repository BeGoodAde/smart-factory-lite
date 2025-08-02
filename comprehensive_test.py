#!/usr/bin/env python3
"""
Smart Factory Lite - Comprehensive Test Suite
Tests all components of the Smart Factory Lite system
"""

import sys
import subprocess
import importlib
import traceback
from pathlib import Path

def test_imports():
    """Test that all required packages can be imported"""
    print("Testing Python package imports...")
    
    # Test PLC simulator imports
    try:
        import pymodbus
        print("✅ pymodbus - OK")
    except ImportError as e:
        print(f"❌ pymodbus - FAILED: {e}")
        return False
    
    # Test Edge Gateway imports
    try:
        import yaml
        import paho.mqtt.client as mqtt
        print("✅ yaml, paho-mqtt - OK")
    except ImportError as e:
        print(f"❌ yaml/paho-mqtt - FAILED: {e}")
        return False
    
    # Test MCP Server imports
    try:
        import fastapi
        import uvicorn
        import pydantic
        print("✅ fastapi, uvicorn, pydantic - OK")
    except ImportError as e:
        print(f"❌ fastapi dependencies - FAILED: {e}")
        print("Run: pip install fastapi uvicorn pydantic")
        return False
    
    return True

def test_python_syntax():
    """Test Python files for syntax errors"""
    print("\nTesting Python file syntax...")
    
    python_files = [
        "phase-1-plc/modbus_plc_simulator.py",
        "phase-1-plc/test_modbus_client.py",
        "phase-2-edge/edge_gateway.py",
        "phase-2-edge/mqtt_test_client.py",
        "phase-3-mcp/mcp_server.py",
        "control.py",
        "test_setup.py"
    ]
    
    all_good = True
    for file_path in python_files:
        try:
            with open(file_path, 'r') as f:
                code = f.read()
            compile(code, file_path, 'exec')
            print(f"✅ {file_path} - Syntax OK")
        except FileNotFoundError:
            print(f"⚠️  {file_path} - File not found")
        except SyntaxError as e:
            print(f"❌ {file_path} - Syntax Error: {e}")
            all_good = False
        except Exception as e:
            print(f"❌ {file_path} - Error: {e}")
            all_good = False
    
    return all_good

def test_configuration_files():
    """Test that configuration files are valid"""
    print("\nTesting configuration files...")
    
    config_files = [
        ("phase-2-edge/config/edge_config.yaml", "yaml"),
        ("docker-compose.yml", "yaml"),
        (".github/workflows/ci.yml", "yaml")
    ]
    
    all_good = True
    for file_path, file_type in config_files:
        try:
            if file_type == "yaml":
                import yaml
                with open(file_path, 'r') as f:
                    yaml.safe_load(f)
            print(f"✅ {file_path} - Valid {file_type.upper()}")
        except FileNotFoundError:
            print(f"⚠️  {file_path} - File not found")
        except Exception as e:
            print(f"❌ {file_path} - Invalid: {e}")
            all_good = False
    
    return all_good

def test_docker_setup():
    """Test Docker configuration"""
    print("\nTesting Docker setup...")
    
    try:
        # Check if docker-compose.yml exists and is valid
        import yaml
        with open("docker-compose.yml", 'r') as f:
            docker_config = yaml.safe_load(f)
        
        if 'services' in docker_config:
            services = list(docker_config['services'].keys())
            print(f"✅ Docker Compose - Found services: {', '.join(services)}")
            return True
        else:
            print("❌ Docker Compose - No services defined")
            return False
    except Exception as e:
        print(f"❌ Docker setup - Error: {e}")
        return False

def test_documentation():
    """Test that all documentation files exist"""
    print("\nTesting documentation...")
    
    required_docs = [
        "README.md",
        "PROJECT_OVERVIEW.md",
        "SETUP.md",
        "CONTRIBUTING.md",
        "LICENSE"
    ]
    
    all_good = True
    for doc in required_docs:
        if Path(doc).exists():
            print(f"✅ {doc} - Exists")
        else:
            print(f"❌ {doc} - Missing")
            all_good = False
    
    return all_good

def test_git_status():
    """Test git repository status"""
    print("\nTesting Git repository...")
    
    try:
        # Check if we're in a git repository
        result = subprocess.run(['git', 'status', '--porcelain'], 
                              capture_output=True, text=True, check=True)
        
        if result.stdout.strip():
            print("⚠️  Git - There are uncommitted changes")
            print("   Run 'git add .' and 'git commit' before publishing")
        else:
            print("✅ Git - Working directory clean")
        
        # Check commits
        result = subprocess.run(['git', 'log', '--oneline', '-5'], 
                              capture_output=True, text=True, check=True)
        commits = result.stdout.strip().split('\n')
        print(f"✅ Git - {len(commits)} recent commits ready")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Git - Error: {e}")
        return False

def main():
    """Run all tests"""
    print("="*60)
    print("SMART FACTORY LITE - COMPREHENSIVE TEST SUITE")
    print("="*60)
    
    tests = [
        ("Python Imports", test_imports),
        ("Python Syntax", test_python_syntax),
        ("Configuration Files", test_configuration_files),
        ("Docker Setup", test_docker_setup),
        ("Documentation", test_documentation),
        ("Git Repository", test_git_status)
    ]
    
    all_passed = True
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            results[test_name] = result
            if not result:
                all_passed = False
        except Exception as e:
            print(f"❌ {test_name} - Exception: {e}")
            traceback.print_exc()
            results[test_name] = False
            all_passed = False
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<20} {status}")
    
    if all_passed:
        print("\n🎉 ALL TESTS PASSED - Ready for GitHub publication!")
        print("\nNext steps:")
        print("1. Create GitHub repository: https://github.com/new")
        print("2. Repository name: smart-factory-lite")
        print("3. Owner: BeGoodAde")
        print("4. Run: git push -u origin main")
    else:
        print("\n⚠️  Some tests failed - Please fix issues before publishing")
    
    print("="*60)
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
