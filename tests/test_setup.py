#!/usr/bin/env python3
"""
Smart Factory Lite - Test Setup and Utilities
Test environment configuration and helper functions
"""

import os
import sys
import subprocess
import time
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import docker
import yaml

class TestEnvironmentSetup:
    """Test environment setup and management"""
    
    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path(__file__).parent.parent
        self.setup_logging()
        self.docker_client = None
        self.test_containers = {}
        
    def setup_logging(self):
        """Setup logging for test setup"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('TestSetup')
        
    def check_prerequisites(self) -> Dict[str, bool]:
        """Check if all test prerequisites are met"""
        checks = {}
        
        # Check Python version
        checks['python_version'] = sys.version_info >= (3, 9)
        
        # Check Docker availability
        try:
            subprocess.run(['docker', '--version'], capture_output=True, check=True)
            checks['docker'] = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            checks['docker'] = False
            
        # Check required Python packages
        required_packages = [
            'pymodbus', 'paho-mqtt', 'fastapi', 'uvicorn',
            'pandas', 'numpy', 'pydantic', 'requests'
        ]
        
        for package in required_packages:
            try:
                __import__(package)
                checks[f'package_{package}'] = True
            except ImportError:
                checks[f'package_{package}'] = False
                
        # Check project structure
        required_files = [
            'requirements.txt',
            'docker-compose.yml',
            'phase-1-plc/modbus_plc_simulator.py',
            'phase-2-edge/edge_gateway.py',
            'phase-3-mcp/mcp_server.py'
        ]
        
        for file_path in required_files:
            full_path = self.project_root / file_path
            checks[f'file_{file_path.replace("/", "_").replace("-", "_")}'] = full_path.exists()
            
        return checks
        
    def install_dependencies(self):
        """Install required dependencies"""
        self.logger.info("📦 Installing dependencies...")
        
        # Install from requirements.txt
        requirements_file = self.project_root / "requirements.txt"
        if requirements_file.exists():
            subprocess.run([
                sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
            ], check=True)
            
        # Install Docker Python client
        subprocess.run([
            sys.executable, "-m", "pip", "install", "docker"
        ], check=True)
        
        self.logger.info("✅ Dependencies installed")
        
    def setup_docker_environment(self) -> bool:
        """Setup Docker test environment"""
        try:
            import docker
            self.docker_client = docker.from_env()
            
            # Pull required images
            required_images = [
                'python:3.9-slim',
                'eclipse-mosquitto:latest'
            ]
            
            for image in required_images:
                self.logger.info(f"🐳 Pulling Docker image: {image}")
                self.docker_client.images.pull(image)
                
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Docker setup failed: {e}")
            return False
            
    def start_mqtt_broker(self) -> bool:
        """Start MQTT broker for testing"""
        try:
            # Check if MQTT broker is already running
            try:
                existing_container = self.docker_client.containers.get('test-mosquitto')
                if existing_container.status == 'running':
                    self.logger.info("📡 MQTT broker already running")
                    return True
                else:
                    existing_container.remove(force=True)
            except:
                pass
                
            # Start new MQTT broker
            container = self.docker_client.containers.run(
                'eclipse-mosquitto:latest',
                name='test-mosquitto',
                ports={'1883/tcp': 1883},
                detach=True,
                remove=True
            )
            
            self.test_containers['mqtt'] = container
            
            # Wait for broker to start
            time.sleep(3)
            
            self.logger.info("📡 MQTT broker started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to start MQTT broker: {e}")
            return False
            
    def create_test_config(self) -> Dict[str, Any]:
        """Create test configuration"""
        config = {
            'test_environment': {
                'plc_host': 'localhost',
                'plc_port': 502,
                'mqtt_broker': 'localhost',
                'mqtt_port': 1883,
                'mcp_api_url': 'http://localhost:8000',
                'test_timeout': 30
            },
            'test_data': {
                'devices': [
                    {
                        'device_id': 'test_plc_001',
                        'device_type': 'plc',
                        'location': 'test_line_1'
                    },
                    {
                        'device_id': 'test_sensor_001',
                        'device_type': 'sensor',
                        'location': 'test_station_1'
                    }
                ],
                'sample_data': {
                    'temperature': [20.0, 25.5, 23.2, 27.1, 24.8],
                    'pressure': [1.0, 1.2, 1.1, 1.3, 1.15],
                    'flow_rate': [100.0, 150.0, 120.0, 180.0, 135.0]
                }
            }
        }
        
        # Save config to file
        config_file = self.project_root / 'test_config.yaml'
        with open(config_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
            
        self.logger.info(f"📝 Test configuration saved to {config_file}")
        return config
        
    def cleanup_test_environment(self):
        """Cleanup test environment"""
        self.logger.info("🧹 Cleaning up test environment...")
        
        # Stop and remove test containers
        for name, container in self.test_containers.items():
            try:
                container.stop()
                container.remove()
                self.logger.info(f"🗑️ Removed container: {name}")
            except Exception as e:
                self.logger.warning(f"Failed to remove container {name}: {e}")
                
        # Remove test artifacts
        test_artifacts = [
            'test_results.log',
            'test_report.json',
            'test_config.yaml'
        ]
        
        for artifact in test_artifacts:
            artifact_path = self.project_root / artifact
            if artifact_path.exists():
                artifact_path.unlink()
                self.logger.info(f"🗑️ Removed: {artifact}")
                
        self.logger.info("✅ Cleanup completed")
        
    def run_health_checks(self) -> Dict[str, bool]:
        """Run health checks for all services"""
        health_checks = {}
        
        # Check MQTT broker
        try:
            import paho.mqtt.client as mqtt
            client = mqtt.Client()
            
            connected = False
            def on_connect(client, userdata, flags, rc):
                nonlocal connected
                connected = (rc == 0)
                
            client.on_connect = on_connect
            client.connect('localhost', 1883, 60)
            client.loop_start()
            time.sleep(2)
            client.loop_stop()
            client.disconnect()
            
            health_checks['mqtt_broker'] = connected
            
        except Exception as e:
            health_checks['mqtt_broker'] = False
            
        # Check MCP server
        try:
            import requests
            response = requests.get('http://localhost:8000/health', timeout=5)
            health_checks['mcp_server'] = response.status_code == 200
        except:
            health_checks['mcp_server'] = False
            
        # Check PLC simulator
        try:
            from pymodbus.client.tcp import ModbusTcpClient
            client = ModbusTcpClient('localhost', port=502)
            connected = client.connect()
            if connected:
                client.close()
            health_checks['plc_simulator'] = connected
        except:
            health_checks['plc_simulator'] = False
            
        return health_checks
        
    def generate_test_data(self, num_samples: int = 100) -> Dict[str, List]:
        """Generate test data for testing"""
        import random
        import time
        
        test_data = {
            'timestamps': [],
            'device_data': []
        }
        
        devices = ['device_001', 'device_002', 'device_003']
        
        for i in range(num_samples):
            timestamp = time.time() - (num_samples - i) * 60  # 1 minute intervals
            test_data['timestamps'].append(timestamp)
            
            device_data = {}
            for device in devices:
                device_data[device] = {
                    'temperature': round(random.uniform(20.0, 30.0), 1),
                    'pressure': round(random.uniform(0.8, 1.5), 2),
                    'flow_rate': round(random.uniform(100.0, 200.0), 1),
                    'vibration': round(random.uniform(0.1, 1.0), 2)
                }
                
            test_data['device_data'].append(device_data)
            
        return test_data
        
    def validate_test_results(self, test_report: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate test results and provide recommendations"""
        issues = []
        
        # Check success rate
        success_rate = test_report.get('test_summary', {}).get('success_rate', 0)
        if success_rate < 80:
            issues.append(f"Low success rate: {success_rate:.1f}% (expected >= 80%)")
            
        # Check for specific failed tests
        failed_tests = [
            result for result in test_report.get('test_results', [])
            if not result.get('passed', False)
        ]
        
        critical_tests = [
            'PLC Instantiation',
            'MQTT Broker Connection',
            'MCP Server Health Check'
        ]
        
        for test in failed_tests:
            test_name = test.get('name', '')
            if test_name in critical_tests:
                issues.append(f"Critical test failed: {test_name}")
                
        # Check performance
        slow_tests = [
            result for result in test_report.get('test_results', [])
            if result.get('duration', 0) > 10  # Tests taking more than 10 seconds
        ]
        
        if slow_tests:
            issues.append(f"Slow tests detected: {len(slow_tests)} tests took > 10s")
            
        return len(issues) == 0, issues

def main():
    """Main test setup function"""
    setup = TestEnvironmentSetup()
    
    try:
        # Check prerequisites
        setup.logger.info("🔍 Checking prerequisites...")
        checks = setup.check_prerequisites()
        
        failed_checks = [check for check, passed in checks.items() if not passed]
        if failed_checks:
            setup.logger.warning(f"❌ Failed checks: {', '.join(failed_checks)}")
            
            # Try to fix some issues automatically
            if any('package_' in check for check in failed_checks):
                setup.install_dependencies()
                
        # Setup Docker environment
        if checks.get('docker', False):
            setup.logger.info("🐳 Setting up Docker environment...")
            if setup.setup_docker_environment():
                setup.start_mqtt_broker()
                
        # Create test configuration
        config = setup.create_test_config()
        
        # Run health checks
        setup.logger.info("🏥 Running health checks...")
        health_status = setup.run_health_checks()
        
        for service, healthy in health_status.items():
            status = "✅" if healthy else "❌"
            setup.logger.info(f"{status} {service}: {'Healthy' if healthy else 'Unhealthy'}")
            
        setup.logger.info("🎯 Test environment setup completed!")
        
        return True
        
    except KeyboardInterrupt:
        setup.logger.info("🛑 Setup interrupted by user")
        return False
    except Exception as e:
        setup.logger.error(f"💥 Setup failed: {e}")
        return False
    finally:
        # Don't cleanup automatically, let user decide
        pass

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
