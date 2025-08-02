#!/usr/bin/env python3
"""
Smart Factory Lite - Setup Testing
Quick validation script to test platform setup

This module provides quick setup validation for the Smart Factory platform.
"""

import time
import logging
import sys
import subprocess
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SetupValidator:
    """Validates Smart Factory Lite setup"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.validation_results = {}
    
    def validate_setup(self) -> bool:
        """Validate complete setup"""
        logger.info("🔍 Smart Factory Lite - Setup Validation")
        logger.info("=" * 50)
        
        validations = [
            ("File Structure", self._validate_file_structure),
            ("Python Dependencies", self._validate_dependencies),
            ("Configuration Files", self._validate_configs),
            ("Docker Setup", self._validate_docker),
        ]
        
        all_valid = True
        
        for name, validator in validations:
            logger.info(f"\n🔧 Validating {name}...")
            try:
                result = validator()
                self.validation_results[name] = result
                if result:
                    logger.info(f"  ✅ {name} - Valid")
                else:
                    logger.info(f"  ❌ {name} - Invalid")
                    all_valid = False
            except Exception as e:
                logger.error(f"  ❌ {name} - Error: {e}")
                self.validation_results[name] = False
                all_valid = False
        
        # Final result
        logger.info("\n" + "=" * 50)
        if all_valid:
            logger.info("✅ SETUP VALIDATION PASSED!")
            logger.info("🚀 Smart Factory Lite is ready to run!")
        else:
            logger.info("❌ SETUP VALIDATION FAILED!")
            logger.info("⚠️ Please fix the issues above before running.")
        
        return all_valid
    
    def _validate_file_structure(self) -> bool:
        """Validate project file structure"""
        required_files = [
            "requirements.txt",
            "docker-compose.yml",
            "phase-1-plc/modbus_plc_simulator.py",
            "phase-1-plc/requirements.txt",
            "phase-2-edge/edge_gateway.py",
            "phase-2-edge/requirements.txt",
            "phase-2-edge/config/edge_config.yaml",
            "phase-3-mcp/mcp_server.py",
            "phase-3-mcp/requirements.txt",
            "docker/plc/Dockerfile",
            "docker/edge/Dockerfile",
            "docker/mcp/Dockerfile",
            "docker/mosquitto/mosquitto.conf",
        ]
        
        missing_files = []
        for file_path in required_files:
            full_path = self.project_root / file_path
            if not full_path.exists():
                missing_files.append(file_path)
        
        if missing_files:
            logger.warning(f"  Missing files: {missing_files}")
            return False
        
        return True
    
    def _validate_dependencies(self) -> bool:
        """Validate Python dependencies"""
        try:
            # Check if pip is available
            subprocess.run([sys.executable, "-m", "pip", "--version"], 
                         check=True, capture_output=True)
            
            # Check main requirements file exists and has content
            main_req = self.project_root / "requirements.txt"
            if not main_req.exists():
                return False
            
            with open(main_req, 'r') as f:
                content = f.read().strip()
                return len(content) > 0
            
        except subprocess.CalledProcessError:
            logger.error("  pip is not available")
            return False
        except Exception as e:
            logger.error(f"  Error checking dependencies: {e}")
            return False
    
    def _validate_configs(self) -> bool:
        """Validate configuration files"""
        config_files = [
            "phase-2-edge/config/edge_config.yaml",
            "docker/mosquitto/mosquitto.conf"
        ]
        
        for config_file in config_files:
            config_path = self.project_root / config_file
            if not config_path.exists():
                logger.warning(f"  Missing config: {config_file}")
                return False
            
            # Check if file has content
            if config_path.stat().st_size == 0:
                logger.warning(f"  Empty config: {config_file}")
                return False
        
        return True
    
    def _validate_docker(self) -> bool:
        """Validate Docker setup"""
        try:
            # Check if docker-compose.yml exists and has content
            docker_compose = self.project_root / "docker-compose.yml"
            if not docker_compose.exists():
                return False
            
            with open(docker_compose, 'r') as f:
                content = f.read().strip()
                if len(content) == 0:
                    return False
            
            # Check if Docker is installed (optional)
            try:
                result = subprocess.run(["docker", "--version"], 
                                      capture_output=True, text=True, timeout=5)
                docker_available = result.returncode == 0
                if docker_available:
                    logger.info(f"  Docker version: {result.stdout.strip()}")
                else:
                    logger.warning("  Docker not available (optional)")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                logger.warning("  Docker not available (optional)")
            
            return True
            
        except Exception as e:
            logger.error(f"  Error checking Docker setup: {e}")
            return False
    
    def quick_test(self) -> bool:
        """Quick smoke test"""
        logger.info("\n🧪 Running Quick Smoke Test...")
        
        try:
            # Test if Python files have valid syntax
            python_files = [
                "phase-1-plc/modbus_plc_simulator.py",
                "phase-2-edge/edge_gateway.py", 
                "phase-3-mcp/mcp_server.py",
                "comprehensive_test.py"
            ]
            
            for py_file in python_files:
                file_path = self.project_root / py_file
                if file_path.exists():
                    # Check syntax
                    result = subprocess.run([
                        sys.executable, "-m", "py_compile", str(file_path)
                    ], capture_output=True)
                    
                    if result.returncode != 0:
                        logger.error(f"  Syntax error in {py_file}")
                        return False
            
            logger.info("  ✅ All Python files have valid syntax")
            return True
            
        except Exception as e:
            logger.error(f"  Quick test failed: {e}")
            return False

def main():
    """Main validation function"""
    print("🔍 Smart Factory Lite - Setup Validation")
    print("=" * 50)
    
    validator = SetupValidator()
    
    try:
        # Run setup validation
        setup_valid = validator.validate_setup()
        
        if setup_valid:
            # Run quick test
            test_valid = validator.quick_test()
            return setup_valid and test_valid
        else:
            return False
        
    except KeyboardInterrupt:
        print("\n🛑 Validation interrupted by user")
        return False
    except Exception as e:
        print(f"❌ Validation error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
