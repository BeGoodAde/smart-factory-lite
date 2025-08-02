#!/usr/bin/env python3
"""
Smart Factory Lite - MCP Server
Model Context Protocol server for AI integration with factory automation

This server provides AI integration capabilities for the Smart Factory Lite
system, allowing AI models to interact with industrial data and processes.
"""

import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

try:
    from fastapi import FastAPI, HTTPException, BackgroundTasks
    from fastapi.responses import JSONResponse
    import uvicorn
    from pydantic import BaseModel
except ImportError:
    print("FastAPI dependencies not installed. Run: pip install fastapi uvicorn")
    exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic models for API requests
class FactoryDataRequest(BaseModel):
    device_id: str
    location: Optional[str] = None
    time_range: Optional[Dict[str, str]] = None

class CommandRequest(BaseModel):
    device_id: str
    command_type: str
    parameters: Optional[Dict[str, Any]] = None

class AIAnalysisRequest(BaseModel):
    data: Dict[str, Any]
    analysis_type: str
    context: Optional[str] = None

@dataclass
class FactoryDevice:
    device_id: str
    device_type: str
    location: str
    status: str
    last_seen: datetime
    data: Dict[str, Any]

class SmartFactoryMCPServer:
    """
    MCP Server for Smart Factory Lite
    
    Provides AI integration capabilities for industrial automation:
    - Factory data retrieval and analysis
    - Device command interface
    - AI-powered insights and recommendations
    - Integration with edge gateways and PLCs
    """
    
    def __init__(self):
        self.app = FastAPI(
            title="Smart Factory Lite MCP Server",
            description="AI integration server for industrial automation",
            version="1.0.0"
        )
        
        # In-memory storage for demo (replace with database in production)
        self.devices: Dict[str, FactoryDevice] = {}
        self.historical_data: List[Dict[str, Any]] = []
        
        # Setup routes
        self._setup_routes()
        
        # Initialize with sample data
        self._initialize_sample_data()
    
    def _setup_routes(self):
        """Setup FastAPI routes"""
        
        @self.app.get("/")
        async def root():
            return {
                "service": "Smart Factory Lite MCP Server",
                "version": "1.0.0",
                "status": "running",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        
        @self.app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "devices_connected": len(self.devices),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        
        @self.app.get("/devices")
        async def list_devices():
            """List all connected factory devices"""
            return {
                "devices": [
                    {
                        "device_id": device.device_id,
                        "device_type": device.device_type,
                        "location": device.location,
                        "status": device.status,
                        "last_seen": device.last_seen.isoformat() + "Z"
                    }
                    for device in self.devices.values()
                ]
            }
        
        @self.app.get("/devices/{device_id}")
        async def get_device(device_id: str):
            """Get specific device information"""
            if device_id not in self.devices:
                raise HTTPException(status_code=404, detail="Device not found")
            
            device = self.devices[device_id]
            return {
                "device_id": device.device_id,
                "device_type": device.device_type,
                "location": device.location,
                "status": device.status,
                "last_seen": device.last_seen.isoformat() + "Z",
                "current_data": device.data
            }
        
        @self.app.post("/devices/{device_id}/data")
        async def receive_device_data(device_id: str, data: Dict[str, Any]):
            """Receive data from factory devices (edge gateways, PLCs)"""
            timestamp = datetime.utcnow()
            
            # Update device info
            if device_id in self.devices:
                self.devices[device_id].last_seen = timestamp
                self.devices[device_id].data = data
                self.devices[device_id].status = "online"
            else:
                # Create new device
                self.devices[device_id] = FactoryDevice(
                    device_id=device_id,
                    device_type=data.get("device_type", "unknown"),
                    location=data.get("location", "unknown"),
                    status="online",
                    last_seen=timestamp,
                    data=data
                )
            
            # Store historical data
            historical_entry = {
                "timestamp": timestamp.isoformat() + "Z",
                "device_id": device_id,
                "data": data
            }
            self.historical_data.append(historical_entry)
            
            # Keep only last 1000 entries for demo
            if len(self.historical_data) > 1000:
                self.historical_data = self.historical_data[-1000:]
            
            logger.info(f"Received data from device {device_id}")
            return {"status": "received", "timestamp": timestamp.isoformat() + "Z"}
        
        @self.app.post("/analyze")
        async def analyze_data(request: AIAnalysisRequest):
            """AI-powered analysis of factory data"""
            try:
                analysis_result = await self._perform_ai_analysis(
                    request.data, 
                    request.analysis_type, 
                    request.context
                )
                return analysis_result
            except Exception as e:
                logger.error(f"Analysis error: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/command")
        async def send_command(request: CommandRequest):
            """Send command to factory device"""
            if request.device_id not in self.devices:
                raise HTTPException(status_code=404, detail="Device not found")
            
            # In a real implementation, this would send the command to the actual device
            # For demo, we'll simulate the command execution
            result = await self._execute_device_command(
                request.device_id,
                request.command_type,
                request.parameters or {}
            )
            
            return result
        
        @self.app.get("/historical/{device_id}")
        async def get_historical_data(device_id: str, limit: int = 100):
            """Get historical data for a device"""
            device_data = [
                entry for entry in self.historical_data 
                if entry["device_id"] == device_id
            ]
            
            # Return most recent entries
            return {
                "device_id": device_id,
                "data_points": device_data[-limit:],
                "total_points": len(device_data)
            }
    
    async def _perform_ai_analysis(self, data: Dict[str, Any], analysis_type: str, context: Optional[str]) -> Dict[str, Any]:
        """
        Perform AI analysis on factory data
        
        In a real implementation, this would integrate with AI/ML models
        """
        timestamp = datetime.utcnow()
        
        if analysis_type == "anomaly_detection":
            # Simulate anomaly detection
            anomalies = []
            if isinstance(data.get("pump_temperature"), (int, float)):
                temp = data["pump_temperature"]
                if temp > 80 or temp < 10:
                    anomalies.append({
                        "type": "temperature_anomaly",
                        "value": temp,
                        "threshold": "10-80°C",
                        "severity": "high" if temp > 90 or temp < 5 else "medium"
                    })
            
            return {
                "analysis_type": "anomaly_detection",
                "timestamp": timestamp.isoformat() + "Z",
                "anomalies_detected": len(anomalies),
                "anomalies": anomalies,
                "status": "completed"
            }
        
        elif analysis_type == "efficiency_analysis":
            # Simulate efficiency analysis
            pump_status = data.get("pump_status", 0)
            efficiency_score = 85 if pump_status == 1 else 20
            
            recommendations = []
            if efficiency_score < 70:
                recommendations.append("Consider maintenance check")
            if pump_status == 0:
                recommendations.append("Pump is offline - check connectivity")
            
            return {
                "analysis_type": "efficiency_analysis",
                "timestamp": timestamp.isoformat() + "Z",
                "efficiency_score": efficiency_score,
                "recommendations": recommendations,
                "status": "completed"
            }
        
        elif analysis_type == "predictive_maintenance":
            # Simulate predictive maintenance analysis
            temp = data.get("pump_temperature", 25)
            status = data.get("pump_status", 0)
            
            maintenance_score = 100
            if temp > 70:
                maintenance_score -= (temp - 70) * 2
            if status == 0:
                maintenance_score -= 50
            
            next_maintenance = "2025-09-01" if maintenance_score > 80 else "2025-08-15"
            
            return {
                "analysis_type": "predictive_maintenance",
                "timestamp": timestamp.isoformat() + "Z",
                "maintenance_score": max(0, maintenance_score),
                "next_maintenance_date": next_maintenance,
                "recommendations": [
                    "Monitor temperature closely" if temp > 60 else "Normal operation",
                    "Schedule inspection" if maintenance_score < 50 else "Maintenance on schedule"
                ],
                "status": "completed"
            }
        
        else:
            raise ValueError(f"Unknown analysis type: {analysis_type}")
    
    async def _execute_device_command(self, device_id: str, command_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute command on factory device
        
        In a real implementation, this would communicate with the actual device
        """
        timestamp = datetime.utcnow()
        
        # Simulate command execution
        if command_type == "start_pump":
            result = {
                "command": "start_pump",
                "device_id": device_id,
                "status": "executed",
                "timestamp": timestamp.isoformat() + "Z",
                "result": "Pump started successfully"
            }
        elif command_type == "stop_pump":
            result = {
                "command": "stop_pump",
                "device_id": device_id,
                "status": "executed",
                "timestamp": timestamp.isoformat() + "Z",
                "result": "Pump stopped successfully"
            }
        elif command_type == "get_status":
            device = self.devices.get(device_id)
            result = {
                "command": "get_status",
                "device_id": device_id,
                "status": "executed",
                "timestamp": timestamp.isoformat() + "Z",
                "result": device.data if device else {"error": "Device not found"}
            }
        else:
            result = {
                "command": command_type,
                "device_id": device_id,
                "status": "error",
                "timestamp": timestamp.isoformat() + "Z",
                "result": f"Unknown command: {command_type}"
            }
        
        logger.info(f"Executed command {command_type} on device {device_id}")
        return result
    
    def _initialize_sample_data(self):
        """Initialize with sample factory data"""
        sample_timestamp = datetime.utcnow()
        
        # Sample PLC device
        self.devices["plc_001"] = FactoryDevice(
            device_id="plc_001",
            device_type="plc",
            location="factory_floor",
            status="online",
            last_seen=sample_timestamp,
            data={
                "pump_status": 1,
                "pump_temperature": 45.2,
                "pressure": 2.3,
                "flow_rate": 15.8
            }
        )
        
        # Sample edge gateway
        self.devices["edge_gateway_001"] = FactoryDevice(
            device_id="edge_gateway_001",
            device_type="edge_gateway",
            location="factory_floor",
            status="online",
            last_seen=sample_timestamp,
            data={
                "connected_devices": 3,
                "data_throughput": "1.2 MB/min",
                "cpu_usage": 25.4,
                "memory_usage": 62.1
            }
        )
        
        logger.info("Initialized sample factory data")
    
    def run(self, host: str = "0.0.0.0", port: int = 8000):
        """Run the MCP server"""
        logger.info(f"Starting Smart Factory Lite MCP Server on {host}:{port}")
        uvicorn.run(self.app, host=host, port=port)

def main():
    """Main entry point"""
    print("\n" + "="*60)
    print("SMART FACTORY LITE MCP SERVER")
    print("="*60)
    print("AI Integration Server for Industrial Automation")
    print()
    print("Features:")
    print("- Factory data collection and analysis")
    print("- AI-powered insights and anomaly detection")
    print("- Device command interface")
    print("- Historical data management")
    print()
    print("API Documentation: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print()
    print("Press Ctrl+C to stop...")
    print("="*60)
    
    server = SmartFactoryMCPServer()
    
    try:
        server.run()
    except KeyboardInterrupt:
        print("\nShutting down MCP Server...")
        logger.info("MCP Server stopped")

if __name__ == "__main__":
    main()
