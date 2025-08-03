#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 3: MCP Server
Model Context Protocol Server with AI Integration

This module provides a FastAPI-based MCP server that:
1. Integrates with industrial IoT data streams
2. Provides AI-powered analytics and predictions
3. Offers RESTful APIs for device management
4. Enables real-time monitoring and control
"""

import asyncio
import json
import logging
import time
import signal
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import uuid

# FastAPI and dependencies
try:
    from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel, Field
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    print("Warning: FastAPI not available. Install with: pip install fastapi uvicorn")
    FASTAPI_AVAILABLE = False

# Optional ML dependencies
try:
    import numpy as np
    import pandas as pd
    ML_AVAILABLE = True
except ImportError:
    print("Warning: ML libraries not available. Install with: pip install numpy pandas")
    ML_AVAILABLE = False

# MQTT Client for data reception
try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    print("Warning: MQTT not available. Install with: pip install paho-mqtt")
    MQTT_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mcp_server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Pydantic models for API requests/responses
class DeviceCommand(BaseModel):
    device_id: str = Field(..., description="Device identifier")
    command: str = Field(..., description="Command to execute")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Command parameters")

class DeviceData(BaseModel):
    device_id: str
    timestamp: str
    pump_status: int
    pump_speed: int
    pump_temperature: float
    pump_pressure: float
    pump_flow_rate: float
    line_status: int
    production_count: int
    quality_score: float
    ambient_temperature: float
    humidity: float
    vibration_x: float
    vibration_y: float
    vibration_z: float
    system_status: int
    error_code: int
    uptime_hours: int
    energy_consumption: float

class AnalysisRequest(BaseModel):
    device_id: str
    data_points: int = Field(default=100, description="Number of data points to analyze")
    analysis_type: str = Field(default="anomaly", description="Type of analysis to perform")

class AlertRule(BaseModel):
    rule_id: str
    device_id: str
    parameter: str
    condition: str  # "greater_than", "less_than", "equals"
    threshold: float
    severity: str  # "info", "warning", "error", "critical"
    enabled: bool = True

@dataclass
class DeviceStatus:
    """Device status information"""
    device_id: str
    online: bool
    last_seen: str
    data_points: int
    alerts_count: int
    health_score: float

class SmartFactoryMCPServer:
    """Smart Factory MCP Server with AI Integration"""
    
    def __init__(self):
        self.app = FastAPI(
            title="Smart Factory Lite MCP Server",
            description="Model Context Protocol Server for Industrial IoT Automation",
            version="1.0.0",
            docs_url="/docs",
            redoc_url="/redoc"
        )
        
        # Data storage
        self.devices: Dict[str, DeviceStatus] = {}
        self.device_data: Dict[str, List[DeviceData]] = {}
        self.historical_data: Dict[str, List[Dict[str, Any]]] = {}
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: List[Dict[str, Any]] = []
        
        # MQTT client for data reception
        self.mqtt_client = None
        self.mqtt_connected = False
        
        # Server statistics
        self.server_stats = {
            "start_time": time.time(),
            "requests_handled": 0,
            "data_points_received": 0,
            "alerts_generated": 0,
            "devices_connected": 0
        }
        
        self.setup_fastapi()
        self.setup_default_alert_rules()
        
        logger.info("Smart Factory MCP Server initialized")
    
    def setup_fastapi(self):
        """Setup FastAPI application with routes and middleware"""
        
        # CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Request counter middleware
        @self.app.middleware("http")
        async def count_requests(request, call_next):
            self.server_stats["requests_handled"] += 1
            response = await call_next(request)
            return response
        
        # Define routes
        self.setup_routes()
    
    def setup_routes(self):
        """Setup API routes"""
        
        @self.app.get("/")
        async def root():
            """Root endpoint with server information"""
            uptime = time.time() - self.server_stats["start_time"]
            
            return {
                "service": "Smart Factory Lite MCP Server",
                "version": "1.0.0",
                "status": "online",
                "uptime_seconds": int(uptime),
                "mqtt_connected": self.mqtt_connected,
                "statistics": self.server_stats,
                "capabilities": [
                    "device_management",
                    "ai_analytics", 
                    "real_time_monitoring",
                    "predictive_maintenance",
                    "anomaly_detection",
                    "alert_management"
                ]
            }
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            
            health_status = {
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "checks": {
                    "fastapi": True,
                    "mqtt": self.mqtt_connected,
                    "data_storage": len(self.device_data) > 0,
                    "ai_ml": ML_AVAILABLE
                }
            }
            
            # Overall health
            all_healthy = all(health_status["checks"].values())
            health_status["status"] = "healthy" if all_healthy else "degraded"
            
            return health_status
        
        @self.app.get("/devices")
        async def list_devices():
            """List all connected devices"""
            
            device_list = []
            for device_id, status in self.devices.items():
                device_info = asdict(status)
                device_info["latest_data"] = self.get_latest_device_data(device_id)
                device_list.append(device_info)
            
            return {
                "devices": device_list,
                "total_count": len(device_list),
                "online_count": sum(1 for d in self.devices.values() if d.online)
            }
        
        @self.app.get("/devices/{device_id}")
        async def get_device(device_id: str):
            """Get specific device information"""
            
            if device_id not in self.devices:
                raise HTTPException(status_code=404, detail="Device not found")
            
            device_status = self.devices[device_id]
            latest_data = self.get_latest_device_data(device_id)
            device_alerts = [alert for alert in self.active_alerts if alert.get("device_id") == device_id]
            
            return {
                "device_status": asdict(device_status),
                "latest_data": latest_data,
                "active_alerts": device_alerts,
                "historical_data_points": len(self.device_data.get(device_id, [])),
                "health_metrics": self.calculate_device_health(device_id)
            }
        
        @self.app.post("/devices/{device_id}/data")
        async def receive_device_data(device_id: str, data: DeviceData):
            """Receive data from device or edge gateway"""
            
            try:
                # Update device status
                self.update_device_status(device_id, data)
                
                # Store data
                if device_id not in self.device_data:
                    self.device_data[device_id] = []
                
                self.device_data[device_id].append(data)
                
                # Maintain data buffer size (keep last 1000 points)
                if len(self.device_data[device_id]) > 1000:
                    self.device_data[device_id] = self.device_data[device_id][-1000:]
                
                # Process alerts
                await self.process_device_alerts(device_id, data)
                
                # Update statistics
                self.server_stats["data_points_received"] += 1
                
                return {
                    "status": "success",
                    "device_id": device_id,
                    "timestamp": data.timestamp,
                    "data_points_stored": len(self.device_data[device_id])
                }
                
            except Exception as e:
                logger.error(f"Error receiving device data: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/analyze")
        async def analyze_data(request: AnalysisRequest):
            """Perform AI analysis on device data"""
            
            if request.device_id not in self.device_data:
                raise HTTPException(status_code=404, detail="Device not found")
            
            try:
                analysis_result = await self.perform_ai_analysis(
                    request.device_id,
                    request.data_points,
                    request.analysis_type
                )
                
                return {
                    "device_id": request.device_id,
                    "analysis_type": request.analysis_type,
                    "data_points_analyzed": request.data_points,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "results": analysis_result
                }
                
            except Exception as e:
                logger.error(f"Error performing analysis: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/command")
        async def send_command(command: DeviceCommand, background_tasks: BackgroundTasks):
            """Send command to device"""
            
            try:
                # Add command to background processing
                background_tasks.add_task(self.execute_device_command, command)
                
                command_id = str(uuid.uuid4())
                
                return {
                    "command_id": command_id,
                    "status": "queued",
                    "device_id": command.device_id,
                    "command": command.command,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                
            except Exception as e:
                logger.error(f"Error sending command: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/historical/{device_id}")
        async def get_historical_data(
            device_id: str,
            hours: int = 24,
            parameter: Optional[str] = None
        ):
            """Get historical data for device"""
            
            if device_id not in self.device_data:
                raise HTTPException(status_code=404, detail="Device not found")
            
            try:
                cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
                historical_data = []
                
                for data_point in self.device_data[device_id]:
                    data_time = datetime.fromisoformat(data_point.timestamp.replace('Z', '+00:00'))
                    
                    if data_time >= cutoff_time:
                        if parameter:
                            # Return specific parameter
                            value = getattr(data_point, parameter, None)
                            if value is not None:
                                historical_data.append({
                                    "timestamp": data_point.timestamp,
                                    "value": value
                                })
                        else:
                            # Return all data
                            historical_data.append(asdict(data_point))
                
                return {
                    "device_id": device_id,
                    "parameter": parameter,
                    "hours": hours,
                    "data_points": len(historical_data),
                    "data": historical_data
                }
                
            except Exception as e:
                logger.error(f"Error retrieving historical data: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/alerts")
        async def get_alerts(device_id: Optional[str] = None):
            """Get active alerts"""
            
            alerts = self.active_alerts
            
            if device_id:
                alerts = [alert for alert in alerts if alert.get("device_id") == device_id]
            
            return {
                "alerts": alerts,
                "total_count": len(alerts),
                "device_filter": device_id
            }
        
        @self.app.get("/statistics")
        async def get_statistics():
            """Get server and system statistics"""
            
            uptime = time.time() - self.server_stats["start_time"]
            
            # Calculate data rates
            data_rate = self.server_stats["data_points_received"] / max(uptime, 1)
            request_rate = self.server_stats["requests_handled"] / max(uptime, 1)
            
            return {
                "server": {
                    "uptime_seconds": int(uptime),
                    "uptime_formatted": str(timedelta(seconds=int(uptime))),
                    "requests_per_second": round(request_rate, 2),
                    "data_points_per_second": round(data_rate, 2)
                },
                "devices": {
                    "total_devices": len(self.devices),
                    "online_devices": sum(1 for d in self.devices.values() if d.online),
                    "total_data_points": sum(len(data) for data in self.device_data.values())
                },
                "alerts": {
                    "active_alerts": len(self.active_alerts),
                    "total_generated": self.server_stats["alerts_generated"],
                    "alert_rules": len(self.alert_rules)
                },
                "raw_stats": self.server_stats
            }
    
    def setup_default_alert_rules(self):
        """Setup default alert rules for device monitoring"""
        
        default_rules = [
            AlertRule(
                rule_id="high_temperature",
                device_id="*",  # Apply to all devices
                parameter="pump_temperature",
                condition="greater_than",
                threshold=80.0,
                severity="warning"
            ),
            AlertRule(
                rule_id="low_quality",
                device_id="*",
                parameter="quality_score",
                condition="less_than",
                threshold=90.0,
                severity="warning"
            ),
            AlertRule(
                rule_id="system_error",
                device_id="*",
                parameter="error_code",
                condition="greater_than",
                threshold=0,
                severity="error"
            ),
            AlertRule(
                rule_id="high_vibration",
                device_id="*",
                parameter="vibration_x",
                condition="greater_than",
                threshold=0.5,
                severity="warning"
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.rule_id] = rule
        
        logger.info(f"Setup {len(default_rules)} default alert rules")
    
    def update_device_status(self, device_id: str, data: DeviceData):
        """Update device status information"""
        
        if device_id not in self.devices:
            self.devices[device_id] = DeviceStatus(
                device_id=device_id,
                online=True,
                last_seen=data.timestamp,
                data_points=0,
                alerts_count=0,
                health_score=100.0
            )
            self.server_stats["devices_connected"] += 1
            logger.info(f"New device registered: {device_id}")
        
        device = self.devices[device_id]
        device.online = True
        device.last_seen = data.timestamp
        device.data_points += 1
        device.health_score = self.calculate_device_health(device_id)
    
    def get_latest_device_data(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get latest data point for device"""
        
        if device_id in self.device_data and self.device_data[device_id]:
            latest = self.device_data[device_id][-1]
            return asdict(latest)
        
        return None
    
    def calculate_device_health(self, device_id: str) -> float:
        """Calculate device health score based on various factors"""
        
        if device_id not in self.device_data or not self.device_data[device_id]:
            return 50.0  # Unknown health
        
        try:
            recent_data = self.device_data[device_id][-10:]  # Last 10 data points
            health_score = 100.0
            
            for data in recent_data:
                # Penalize for errors
                if data.error_code > 0:
                    health_score -= 10
                
                # Penalize for high temperature
                if data.pump_temperature > 80:
                    health_score -= 5
                
                # Penalize for low quality
                if data.quality_score < 90:
                    health_score -= 3
                
                # Penalize for high vibration
                max_vibration = max(data.vibration_x, data.vibration_y, data.vibration_z)
                if max_vibration > 0.5:
                    health_score -= 5
            
            return max(0.0, min(100.0, health_score))
            
        except Exception as e:
            logger.error(f"Error calculating device health: {e}")
            return 50.0
    
    async def process_device_alerts(self, device_id: str, data: DeviceData):
        """Process alert rules for incoming device data"""
        
        try:
            for rule_id, rule in self.alert_rules.items():
                if not rule.enabled:
                    continue
                
                # Check if rule applies to this device
                if rule.device_id != "*" and rule.device_id != device_id:
                    continue
                
                # Get parameter value
                parameter_value = getattr(data, rule.parameter, None)
                if parameter_value is None:
                    continue
                
                # Check condition
                alert_triggered = False
                
                if rule.condition == "greater_than" and parameter_value > rule.threshold:
                    alert_triggered = True
                elif rule.condition == "less_than" and parameter_value < rule.threshold:
                    alert_triggered = True
                elif rule.condition == "equals" and parameter_value == rule.threshold:
                    alert_triggered = True
                
                if alert_triggered:
                    alert = {
                        "alert_id": str(uuid.uuid4()),
                        "rule_id": rule_id,
                        "device_id": device_id,
                        "parameter": rule.parameter,
                        "value": parameter_value,
                        "threshold": rule.threshold,
                        "condition": rule.condition,
                        "severity": rule.severity,
                        "timestamp": data.timestamp,
                        "message": f"{rule.parameter} {rule.condition} {rule.threshold} (current: {parameter_value})"
                    }
                    
                    # Check if similar alert already exists (avoid spam)
                    existing_alert = any(
                        a["rule_id"] == rule_id and a["device_id"] == device_id
                        for a in self.active_alerts[-10:]  # Check last 10 alerts
                    )
                    
                    if not existing_alert:
                        self.active_alerts.append(alert)
                        self.server_stats["alerts_generated"] += 1
                        
                        # Update device alert count
                        if device_id in self.devices:
                            self.devices[device_id].alerts_count += 1
                        
                        logger.warning(f"ALERT [{rule.severity}]: {alert['message']}")
            
            # Cleanup old alerts (keep last 100)
            if len(self.active_alerts) > 100:
                self.active_alerts = self.active_alerts[-100:]
                
        except Exception as e:
            logger.error(f"Error processing alerts: {e}")
    
    async def perform_ai_analysis(self, device_id: str, data_points: int, analysis_type: str) -> Dict[str, Any]:
        """Perform AI analysis on device data"""
        
        if not ML_AVAILABLE:
            return {
                "error": "ML libraries not available",
                "recommendation": "Install numpy and pandas for AI analysis"
            }
        
        try:
            # Get recent data
            device_data = self.device_data.get(device_id, [])
            recent_data = device_data[-data_points:] if device_data else []
            
            if len(recent_data) < 10:
                return {
                    "error": "Insufficient data for analysis",
                    "data_points_available": len(recent_data),
                    "minimum_required": 10
                }
            
            # Convert to DataFrame for analysis
            df_data = []
            for data in recent_data:
                df_data.append(asdict(data))
            
            df = pd.DataFrame(df_data)
            
            # Perform analysis based on type
            if analysis_type == "anomaly":
                return self.detect_anomalies(df)
            elif analysis_type == "trend":
                return self.analyze_trends(df)
            elif analysis_type == "prediction":
                return self.predict_maintenance(df)
            elif analysis_type == "efficiency":
                return self.analyze_efficiency(df)
            else:
                return {"error": f"Unknown analysis type: {analysis_type}"}
            
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return {"error": str(e)}
    
    def detect_anomalies(self, df: 'pd.DataFrame') -> Dict[str, Any]:
        """Detect anomalies in device data"""
        
        try:
            anomalies = []
            
            # Temperature anomaly detection
            temp_mean = df['pump_temperature'].mean()
            temp_std = df['pump_temperature'].std()
            temp_threshold = temp_mean + (2 * temp_std)
            
            if df['pump_temperature'].iloc[-1] > temp_threshold:
                anomalies.append({
                    "parameter": "pump_temperature",
                    "type": "statistical_outlier",
                    "current_value": float(df['pump_temperature'].iloc[-1]),
                    "threshold": float(temp_threshold),
                    "severity": "medium"
                })
            
            # Vibration anomaly detection
            vibration_cols = ['vibration_x', 'vibration_y', 'vibration_z']
            for col in vibration_cols:
                vib_mean = df[col].mean()
                vib_std = df[col].std()
                vib_threshold = vib_mean + (2 * vib_std)
                
                if df[col].iloc[-1] > vib_threshold:
                    anomalies.append({
                        "parameter": col,
                        "type": "vibration_spike",
                        "current_value": float(df[col].iloc[-1]),
                        "threshold": float(vib_threshold),
                        "severity": "high"
                    })
            
            # Quality trend anomaly
            if len(df) >= 5:
                recent_quality = df['quality_score'].tail(5).mean()
                overall_quality = df['quality_score'].mean()
                
                if recent_quality < (overall_quality - 5):
                    anomalies.append({
                        "parameter": "quality_score",
                        "type": "declining_trend",
                        "recent_average": float(recent_quality),
                        "overall_average": float(overall_quality),
                        "severity": "medium"
                    })
            
            return {
                "anomalies_detected": len(anomalies),
                "anomalies": anomalies,
                "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
                "data_points_analyzed": len(df)
            }
            
        except Exception as e:
            return {"error": f"Anomaly detection failed: {e}"}
    
    def analyze_trends(self, df: 'pd.DataFrame') -> Dict[str, Any]:
        """Analyze trends in device data"""
        
        try:
            trends = {}
            
            # Temperature trend
            temp_trend = np.polyfit(range(len(df)), df['pump_temperature'], 1)[0]
            trends['temperature'] = {
                "slope": float(temp_trend),
                "direction": "increasing" if temp_trend > 0 else "decreasing",
                "rate": f"{abs(temp_trend):.3f} °C per data point"
            }
            
            # Production efficiency trend
            if df['production_count'].iloc[-1] > df['production_count'].iloc[0]:
                production_rate = (df['production_count'].iloc[-1] - df['production_count'].iloc[0]) / len(df)
                trends['production'] = {
                    "rate": float(production_rate),
                    "total_produced": int(df['production_count'].iloc[-1] - df['production_count'].iloc[0]),
                    "efficiency": "good" if production_rate > 0.5 else "moderate"
                }
            
            # Energy consumption trend
            energy_trend = np.polyfit(range(len(df)), df['energy_consumption'], 1)[0]
            trends['energy'] = {
                "slope": float(energy_trend),
                "direction": "increasing" if energy_trend > 0 else "stable",
                "rate": f"{abs(energy_trend):.3f} kWh per data point"
            }
            
            return {
                "trends": trends,
                "analysis_period": len(df),
                "analysis_timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            return {"error": f"Trend analysis failed: {e}"}
    
    def predict_maintenance(self, df: 'pd.DataFrame') -> Dict[str, Any]:
        """Predict maintenance needs based on device data"""
        
        try:
            maintenance_indicators = {}
            
            # Temperature-based prediction
            avg_temp = df['pump_temperature'].mean()
            max_temp = df['pump_temperature'].max()
            
            if avg_temp > 70:
                temp_risk = "high"
                temp_days = 7
            elif avg_temp > 60:
                temp_risk = "medium"
                temp_days = 14
            else:
                temp_risk = "low"
                temp_days = 30
            
            maintenance_indicators['temperature'] = {
                "risk_level": temp_risk,
                "predicted_maintenance_days": temp_days,
                "current_average": float(avg_temp),
                "peak_temperature": float(max_temp)
            }
            
            # Vibration-based prediction
            max_vibration = df[['vibration_x', 'vibration_y', 'vibration_z']].max().max()
            avg_vibration = df[['vibration_x', 'vibration_y', 'vibration_z']].mean().mean()
            
            if max_vibration > 0.8:
                vib_risk = "high"
                vib_days = 3
            elif avg_vibration > 0.3:
                vib_risk = "medium"
                vib_days = 10
            else:
                vib_risk = "low"
                vib_days = 30
            
            maintenance_indicators['vibration'] = {
                "risk_level": vib_risk,
                "predicted_maintenance_days": vib_days,
                "max_vibration": float(max_vibration),
                "average_vibration": float(avg_vibration)
            }
            
            # Overall recommendation
            min_days = min(temp_days, vib_days)
            if min_days <= 7:
                overall_risk = "high"
                recommendation = "Schedule immediate maintenance inspection"
            elif min_days <= 14:
                overall_risk = "medium"
                recommendation = "Plan maintenance within 2 weeks"
            else:
                overall_risk = "low"
                recommendation = "Normal maintenance schedule"
            
            return {
                "overall_risk": overall_risk,
                "maintenance_recommendation": recommendation,
                "predicted_maintenance_days": min_days,
                "indicators": maintenance_indicators,
                "analysis_timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            return {"error": f"Maintenance prediction failed: {e}"}
    
    def analyze_efficiency(self, df: 'pd.DataFrame') -> Dict[str, Any]:
        """Analyze system efficiency metrics"""
        
        try:
            efficiency_metrics = {}
            
            # Production efficiency
            running_time = (df['pump_status'] == 1).sum()
            total_time = len(df)
            uptime_percentage = (running_time / total_time) * 100
            
            # Quality efficiency
            avg_quality = df['quality_score'].mean()
            quality_consistency = df['quality_score'].std()
            
            # Energy efficiency
            total_energy = df['energy_consumption'].iloc[-1] - df['energy_consumption'].iloc[0]
            total_production = df['production_count'].iloc[-1] - df['production_count'].iloc[0]
            
            energy_per_unit = total_energy / max(total_production, 1)
            
            efficiency_metrics = {
                "uptime_percentage": float(uptime_percentage),
                "average_quality": float(avg_quality),
                "quality_consistency": float(quality_consistency),
                "energy_per_unit": float(energy_per_unit),
                "total_production": int(total_production),
                "total_energy_consumed": float(total_energy)
            }
            
            # Overall efficiency score
            efficiency_score = (
                (uptime_percentage * 0.4) +
                (avg_quality * 0.4) +
                (max(0, 100 - quality_consistency * 10) * 0.2)
            )
            
            efficiency_metrics["overall_efficiency_score"] = float(efficiency_score)
            
            if efficiency_score >= 90:
                efficiency_rating = "excellent"
            elif efficiency_score >= 80:
                efficiency_rating = "good"
            elif efficiency_score >= 70:
                efficiency_rating = "fair"
            else:
                efficiency_rating = "poor"
            
            efficiency_metrics["efficiency_rating"] = efficiency_rating
            
            return {
                "efficiency_metrics": efficiency_metrics,
                "analysis_period": len(df),
                "analysis_timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            return {"error": f"Efficiency analysis failed: {e}"}
    
    async def execute_device_command(self, command: DeviceCommand):
        """Execute command on device (background task)"""
        
        try:
            logger.info(f"Executing command {command.command} on device {command.device_id}")
            
            # In a real implementation, this would send commands via MQTT or direct API
            # For now, we'll just log the command
            
            if command.command == "start_pump":
                logger.info(f"Starting pump on device {command.device_id}")
            elif command.command == "stop_pump":
                logger.info(f"Stopping pump on device {command.device_id}")
            elif command.command == "set_speed":
                speed = command.parameters.get("speed", 0)
                logger.info(f"Setting pump speed to {speed} RPM on device {command.device_id}")
            
            # Simulate command execution delay
            await asyncio.sleep(1)
            
            logger.info(f"Command {command.command} completed for device {command.device_id}")
            
        except Exception as e:
            logger.error(f"Error executing command: {e}")
    
    def setup_mqtt_client(self, broker: str = "localhost", port: int = 1883):
        """Setup MQTT client for receiving data from edge gateway"""
        
        if not MQTT_AVAILABLE:
            logger.warning("MQTT not available - data reception via MQTT disabled")
            return False
        
        try:
            self.mqtt_client = mqtt.Client(
                client_id="smart_factory_mcp_server",
                protocol=mqtt.MQTTv311,
                clean_session=True
            )
            
            self.mqtt_client.on_connect = self.on_mqtt_connect
            self.mqtt_client.on_disconnect = self.on_mqtt_disconnect
            self.mqtt_client.on_message = self.on_mqtt_message
            
            self.mqtt_client.connect(broker, port, 60)
            self.mqtt_client.loop_start()
            
            logger.info(f"MQTT client setup for {broker}:{port}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup MQTT client: {e}")
            return False
    
    def on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        
        if rc == 0:
            self.mqtt_connected = True
            logger.info("Connected to MQTT broker")
            
            # Subscribe to data topics
            client.subscribe("factory/+/data", qos=1)
            client.subscribe("factory/+/status", qos=1)
            
        else:
            logger.error(f"Failed to connect to MQTT broker: {rc}")
    
    def on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        
        self.mqtt_connected = False
        logger.warning(f"Disconnected from MQTT broker: {rc}")
    
    def on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages"""
        
        try:
            topic_parts = msg.topic.split('/')
            if len(topic_parts) >= 3:
                device_id = topic_parts[1]
                message_type = topic_parts[2]
                
                payload = json.loads(msg.payload.decode())
                
                if message_type == "data":
                    # Convert MQTT payload to DeviceData model
                    device_data = DeviceData(**payload)
                    
                    # Process the data (same as API endpoint)
                    asyncio.create_task(self.receive_device_data_async(device_id, device_data))
                    
                logger.debug(f"Processed MQTT message from {device_id}: {message_type}")
                
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
    
    async def receive_device_data_async(self, device_id: str, data: DeviceData):
        """Async version of device data reception for MQTT"""
        
        try:
            # Update device status
            self.update_device_status(device_id, data)
            
            # Store data
            if device_id not in self.device_data:
                self.device_data[device_id] = []
            
            self.device_data[device_id].append(data)
            
            # Maintain data buffer size
            if len(self.device_data[device_id]) > 1000:
                self.device_data[device_id] = self.device_data[device_id][-1000:]
            
            # Process alerts
            await self.process_device_alerts(device_id, data)
            
            # Update statistics
            self.server_stats["data_points_received"] += 1
            
        except Exception as e:
            logger.error(f"Error processing MQTT device data: {e}")

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    logger.info("Shutdown signal received. Stopping MCP server...")
    sys.exit(0)

def main():
    """Main entry point for MCP server"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Smart Factory MCP Server")
    parser.add_argument("--host", default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    parser.add_argument("--mqtt-broker", help="MQTT broker hostname")
    parser.add_argument("--mqtt-port", type=int, default=1883, help="MQTT port")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    if not FASTAPI_AVAILABLE:
        print("Error: FastAPI not available")
        print("Please install FastAPI and uvicorn: pip install fastapi uvicorn")
        sys.exit(1)
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create MCP server
    mcp_server = SmartFactoryMCPServer()
    
    # Setup MQTT if requested
    if args.mqtt_broker:
        mcp_server.setup_mqtt_client(args.mqtt_broker, args.mqtt_port)
    
    try:
        logger.info("="*60)
        logger.info("SMART FACTORY LITE - MCP SERVER")
        logger.info("="*60)
        logger.info(f"Server: http://{args.host}:{args.port}")
        logger.info(f"API Documentation: http://{args.host}:{args.port}/docs")
        logger.info(f"Health Check: http://{args.host}:{args.port}/health")
        
        if args.mqtt_broker:
            logger.info(f"MQTT Broker: {args.mqtt_broker}:{args.mqtt_port}")
        
        logger.info("")
        logger.info("Available Endpoints:")
        logger.info("  GET  /                     - Server information")
        logger.info("  GET  /health              - Health check")
        logger.info("  GET  /devices             - List devices")
        logger.info("  GET  /devices/{id}        - Device details")
        logger.info("  POST /devices/{id}/data   - Receive device data")
        logger.info("  POST /analyze             - AI analysis")
        logger.info("  POST /command             - Send commands")
        logger.info("  GET  /historical/{id}     - Historical data")
        logger.info("  GET  /alerts              - Active alerts")
        logger.info("  GET  /statistics          - Server statistics")
        logger.info("")
        logger.info("Press Ctrl+C to stop")
        logger.info("="*60)
        
        # Start the server
        uvicorn.run(
            mcp_server.app,
            host=args.host,
            port=args.port,
            reload=args.reload,
            log_level="info"
        )
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"MCP server error: {e}")
    finally:
        # Cleanup
        if mcp_server.mqtt_client:
            mcp_server.mqtt_client.loop_stop()
            mcp_server.mqtt_client.disconnect()
        
        logger.info("Smart Factory MCP Server shut down")

if __name__ == "__main__":
    main()