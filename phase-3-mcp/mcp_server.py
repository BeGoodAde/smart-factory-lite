#!/usr/bin/env python3
"""
Smart Factory Lite - Phase 3: MCP Server
Model Context Protocol Server with AI Integration and FastAPI REST APIs

This module provides AI-powered analytics and control for the Smart Factory platform.
It implements the Model Context Protocol (MCP) for AI integration with industrial systems.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
import statistics
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pydantic models for API requests/responses
class DeviceData(BaseModel):
    device_id: str
    timestamp: str
    data: Dict[str, Any]

class AnalysisRequest(BaseModel):
    device_id: str
    data_points: List[Dict[str, Any]]
    analysis_type: str = "anomaly_detection"

class CommandRequest(BaseModel):
    device_id: str
    command: str
    parameters: Dict[str, Any] = {}

class AnalysisResult(BaseModel):
    analysis_id: str
    device_id: str
    analysis_type: str
    timestamp: str
    results: Dict[str, Any]
    recommendations: List[str]

@dataclass
class DeviceStatus:
    device_id: str
    name: str
    device_type: str
    status: str
    last_update: datetime
    health_score: float
    alerts: List[str]

class SmartFactoryMCPServer:
    """Smart Factory MCP Server with AI Integration"""
    
    def __init__(self):
        self.app = FastAPI(
            title="Smart Factory Lite MCP Server",
            description="AI-powered IoT automation platform with industrial protocol integration",
            version="1.0.0"
        )
        
        # Add CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Data storage
        self.devices: Dict[str, DeviceStatus] = {}
        self.historical_data: Dict[str, List[Dict[str, Any]]] = {}
        self.analysis_cache: Dict[str, AnalysisResult] = {}
        
        # AI models and analytics
        self.anomaly_thresholds = {
            'temperature': {'min': -10, 'max': 85, 'std_dev_limit': 2.0},
            'pressure': {'min': 0, 'max': 8, 'std_dev_limit': 2.0},
            'flow_rate': {'min': 0, 'max': 180, 'std_dev_limit': 2.0},
            'power_consumption': {'min': 0, 'max': 2000, 'std_dev_limit': 2.0}
        }
        
        # Setup routes
        self._setup_routes()
        
        # Initialize default devices
        self._initialize_devices()
    
    def _initialize_devices(self):
        """Initialize default device registry"""
        devices = [
            DeviceStatus("pump_1", "Main Pump", "centrifugal_pump", "offline", datetime.utcnow(), 100.0, []),
            DeviceStatus("pump_2", "Backup Pump", "centrifugal_pump", "offline", datetime.utcnow(), 100.0, []),
            DeviceStatus("temp_sensor_1", "System Temperature Sensor", "temperature_sensor", "offline", datetime.utcnow(), 100.0, []),
            DeviceStatus("pressure_sensor_1", "System Pressure Sensor", "pressure_sensor", "offline", datetime.utcnow(), 100.0, []),
            DeviceStatus("flow_meter_1", "Flow Rate Meter", "flow_meter", "offline", datetime.utcnow(), 100.0, []),
        ]
        
        for device in devices:
            self.devices[device.device_id] = device
            self.historical_data[device.device_id] = []
    
    def _setup_routes(self):
        """Setup FastAPI routes"""
        
        @self.app.get("/")
        async def root():
            """Root endpoint with service information"""
            return {
                "service": "Smart Factory Lite MCP Server",
                "version": "1.0.0",
                "status": "running",
                "timestamp": datetime.utcnow().isoformat(),
                "endpoints": {
                    "health": "/health",
                    "devices": "/devices",
                    "device_details": "/devices/{device_id}",
                    "receive_data": "/devices/{device_id}/data",
                    "ai_analysis": "/analyze",
                    "send_command": "/command",
                    "historical_data": "/historical/{device_id}"
                }
            }
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            active_devices = len([d for d in self.devices.values() if d.status == "online"])
            total_devices = len(self.devices)
            
            return {
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat(),
                "devices": {
                    "total": total_devices,
                    "online": active_devices,
                    "offline": total_devices - active_devices
                },
                "ai_analytics": {
                    "enabled": True,
                    "cached_analyses": len(self.analysis_cache)
                }
            }
        
        @self.app.get("/devices")
        async def list_devices():
            """List all registered devices"""
            return {
                "devices": [asdict(device) for device in self.devices.values()],
                "total_count": len(self.devices),
                "last_updated": datetime.utcnow().isoformat()
            }
        
        @self.app.get("/devices/{device_id}")
        async def get_device(device_id: str):
            """Get specific device details"""
            if device_id not in self.devices:
                raise HTTPException(status_code=404, detail="Device not found")
            
            device = self.devices[device_id]
            recent_data = self.historical_data[device_id][-10:] if self.historical_data[device_id] else []
            
            return {
                "device": asdict(device),
                "recent_data": recent_data,
                "data_points": len(self.historical_data[device_id])
            }
        
        @self.app.post("/devices/{device_id}/data")
        async def receive_device_data(device_id: str, data: DeviceData, background_tasks: BackgroundTasks):
            """Receive data from devices"""
            
            # Update device status
            if device_id in self.devices:
                self.devices[device_id].status = "online"
                self.devices[device_id].last_update = datetime.utcnow()
            else:
                # Create new device
                self.devices[device_id] = DeviceStatus(
                    device_id=device_id,
                    name=f"Device {device_id}",
                    device_type="unknown",
                    status="online",
                    last_update=datetime.utcnow(),
                    health_score=100.0,
                    alerts=[]
                )
                self.historical_data[device_id] = []
            
            # Store historical data
            data_point = {
                "timestamp": data.timestamp,
                "data": data.data
            }
            self.historical_data[device_id].append(data_point)
            
            # Keep only last 1000 data points
            if len(self.historical_data[device_id]) > 1000:
                self.historical_data[device_id] = self.historical_data[device_id][-1000:]
            
            # Trigger background analysis
            background_tasks.add_task(self._analyze_device_data, device_id, data_point)
            
            return {
                "status": "received",
                "device_id": device_id,
                "timestamp": datetime.utcnow().isoformat(),
                "data_points_stored": len(self.historical_data[device_id])
            }
        
        @self.app.post("/analyze", response_model=AnalysisResult)
        async def analyze_data(request: AnalysisRequest):
            """Perform AI analysis on device data"""
            analysis_id = f"analysis_{int(time.time())}"
            
            if request.analysis_type == "anomaly_detection":
                results = self._detect_anomalies(request.device_id, request.data_points)
            elif request.analysis_type == "predictive_maintenance":
                results = self._predict_maintenance(request.device_id, request.data_points)
            elif request.analysis_type == "efficiency_optimization":
                results = self._optimize_efficiency(request.device_id, request.data_points)
            else:
                raise HTTPException(status_code=400, detail="Unknown analysis type")
            
            analysis_result = AnalysisResult(
                analysis_id=analysis_id,
                device_id=request.device_id,
                analysis_type=request.analysis_type,
                timestamp=datetime.utcnow().isoformat(),
                results=results,
                recommendations=self._generate_recommendations(results)
            )
            
            self.analysis_cache[analysis_id] = analysis_result
            return analysis_result
        
        @self.app.post("/command")
        async def send_command(request: CommandRequest):
            """Send command to device"""
            if request.device_id not in self.devices:
                raise HTTPException(status_code=404, detail="Device not found")
            
            # Simulate command execution
            command_id = f"cmd_{int(time.time())}"
            
            # Log command
            logger.info(f"📤 Command sent to {request.device_id}: {request.command}")
            
            return {
                "command_id": command_id,
                "device_id": request.device_id,
                "command": request.command,
                "parameters": request.parameters,
                "status": "executed",
                "timestamp": datetime.utcnow().isoformat()
            }
        
        @self.app.get("/historical/{device_id}")
        async def get_historical_data(
            device_id: str, 
            limit: int = 100, 
            start_time: Optional[str] = None,
            end_time: Optional[str] = None
        ):
            """Get historical data for device"""
            if device_id not in self.historical_data:
                raise HTTPException(status_code=404, detail="Device not found")
            
            data = self.historical_data[device_id]
            
            # Apply time filtering if specified
            if start_time or end_time:
                filtered_data = []
                for point in data:
                    point_time = datetime.fromisoformat(point['timestamp'].replace('Z', '+00:00'))
                    
                    if start_time and point_time < datetime.fromisoformat(start_time):
                        continue
                    if end_time and point_time > datetime.fromisoformat(end_time):
                        continue
                    
                    filtered_data.append(point)
                data = filtered_data
            
            # Apply limit
            data = data[-limit:] if len(data) > limit else data
            
            return {
                "device_id": device_id,
                "data": data,
                "count": len(data),
                "query_timestamp": datetime.utcnow().isoformat()
            }
    
    def _detect_anomalies(self, device_id: str, data_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect anomalies in device data using statistical analysis"""
        anomalies = []
        metrics = {}
        
        if len(data_points) < 5:
            return {
                "anomalies": [],
                "message": "Insufficient data for anomaly detection",
                "confidence": 0.0
            }
        
        # Extract numeric values for analysis
        for metric in ['temperature', 'pressure', 'flow_rate', 'power_consumption']:
            values = []
            for point in data_points:
                if metric in point.get('data', {}):
                    try:
                        value = float(point['data'][metric])
                        values.append(value)
                    except (ValueError, TypeError):
                        continue
            
            if len(values) >= 3:
                mean_val = statistics.mean(values)
                std_dev = statistics.stdev(values) if len(values) > 1 else 0
                
                metrics[metric] = {
                    'mean': mean_val,
                    'std_dev': std_dev,
                    'min': min(values),
                    'max': max(values),
                    'count': len(values)
                }
                
                # Check for anomalies
                thresholds = self.anomaly_thresholds.get(metric, {})
                
                # Statistical anomalies (beyond 2 standard deviations)
                for i, value in enumerate(values):
                    is_anomaly = False
                    anomaly_type = []
                    
                    if std_dev > 0 and abs(value - mean_val) > (thresholds.get('std_dev_limit', 2.0) * std_dev):
                        is_anomaly = True
                        anomaly_type.append('statistical_outlier')
                    
                    # Range anomalies
                    if value < thresholds.get('min', float('-inf')):
                        is_anomaly = True
                        anomaly_type.append('below_minimum')
                    
                    if value > thresholds.get('max', float('inf')):
                        is_anomaly = True
                        anomaly_type.append('above_maximum')
                    
                    if is_anomaly:
                        anomalies.append({
                            'metric': metric,
                            'value': value,
                            'expected_range': [mean_val - 2*std_dev, mean_val + 2*std_dev],
                            'anomaly_types': anomaly_type,
                            'severity': 'high' if len(anomaly_type) > 1 else 'medium',
                            'data_point_index': i
                        })
        
        confidence = min(1.0, len(data_points) / 20.0)  # Confidence increases with more data
        
        return {
            'anomalies': anomalies,
            'metrics': metrics,
            'anomaly_count': len(anomalies),
            'confidence': confidence,
            'analysis_timestamp': datetime.utcnow().isoformat()
        }
    
    def _predict_maintenance(self, device_id: str, data_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Predict maintenance needs based on data trends"""
        if len(data_points) < 10:
            return {
                "prediction": "insufficient_data",
                "confidence": 0.0,
                "message": "Need at least 10 data points for maintenance prediction"
            }
        
        # Analyze trends in key metrics
        trends = {}
        maintenance_indicators = []
        
        for metric in ['temperature', 'pressure', 'power_consumption']:
            values = []
            timestamps = []
            
            for point in data_points:
                if metric in point.get('data', {}):
                    try:
                        value = float(point['data'][metric])
                        timestamp = datetime.fromisoformat(point.get('timestamp', datetime.utcnow().isoformat()))
                        values.append(value)
                        timestamps.append(timestamp)
                    except (ValueError, TypeError):
                        continue
            
            if len(values) >= 5:
                # Simple trend analysis
                recent_values = values[-5:]
                earlier_values = values[:5] if len(values) >= 10 else values[:-5]
                
                if earlier_values:
                    recent_avg = statistics.mean(recent_values)
                    earlier_avg = statistics.mean(earlier_values)
                    trend_direction = "increasing" if recent_avg > earlier_avg else "decreasing"
                    trend_magnitude = abs(recent_avg - earlier_avg) / earlier_avg
                    
                    trends[metric] = {
                        'direction': trend_direction,
                        'magnitude': trend_magnitude,
                        'recent_average': recent_avg,
                        'historical_average': earlier_avg
                    }
                    
                    # Maintenance indicators
                    if metric == 'temperature' and trend_direction == 'increasing' and trend_magnitude > 0.1:
                        maintenance_indicators.append({
                            'type': 'overheating_trend',
                            'metric': metric,
                            'severity': 'medium' if trend_magnitude < 0.2 else 'high',
                            'description': f'Temperature increasing by {trend_magnitude*100:.1f}%'
                        })
                    
                    if metric == 'power_consumption' and trend_direction == 'increasing' and trend_magnitude > 0.15:
                        maintenance_indicators.append({
                            'type': 'efficiency_degradation',
                            'metric': metric,
                            'severity': 'medium',
                            'description': f'Power consumption increasing by {trend_magnitude*100:.1f}%'
                        })
        
        # Calculate maintenance urgency
        urgency_score = min(len(maintenance_indicators) * 25, 100)
        
        # Predict time to maintenance
        if urgency_score > 75:
            time_to_maintenance = "1-2 weeks"
            priority = "high"
        elif urgency_score > 50:
            time_to_maintenance = "2-4 weeks"
            priority = "medium"
        elif urgency_score > 25:
            time_to_maintenance = "1-2 months"
            priority = "low"
        else:
            time_to_maintenance = ">3 months"
            priority = "none"
        
        return {
            'prediction': 'maintenance_required' if urgency_score > 50 else 'normal_operation',
            'urgency_score': urgency_score,
            'priority': priority,
            'time_to_maintenance': time_to_maintenance,
            'trends': trends,
            'maintenance_indicators': maintenance_indicators,
            'confidence': min(0.9, len(data_points) / 50.0)
        }
    
    def _optimize_efficiency(self, device_id: str, data_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze efficiency and provide optimization recommendations"""
        if len(data_points) < 5:
            return {
                "optimization": "insufficient_data",
                "confidence": 0.0
            }
        
        efficiency_metrics = {}
        optimization_opportunities = []
        
        # Calculate efficiency ratios
        flow_rates = []
        power_consumptions = []
        
        for point in data_points:
            data = point.get('data', {})
            if 'flow_rate' in data and 'power_consumption' in data:
                try:
                    flow = float(data['flow_rate'])
                    power = float(data['power_consumption'])
                    if power > 0:
                        flow_rates.append(flow)
                        power_consumptions.append(power)
                except (ValueError, TypeError):
                    continue
        
        if flow_rates and power_consumptions:
            # Calculate efficiency (flow per unit power)
            efficiencies = [f/p for f, p in zip(flow_rates, power_consumptions) if p > 0]
            
            if efficiencies:
                avg_efficiency = statistics.mean(efficiencies)
                max_efficiency = max(efficiencies)
                min_efficiency = min(efficiencies)
                
                efficiency_metrics = {
                    'average_efficiency': avg_efficiency,
                    'peak_efficiency': max_efficiency,
                    'minimum_efficiency': min_efficiency,
                    'efficiency_variance': statistics.stdev(efficiencies) if len(efficiencies) > 1 else 0,
                    'unit': 'L/min per Watt'
                }
                
                # Optimization opportunities
                if avg_efficiency < max_efficiency * 0.8:
                    optimization_opportunities.append({
                        'type': 'efficiency_improvement',
                        'description': 'System efficiency is below 80% of peak performance',
                        'potential_improvement': f'{((max_efficiency - avg_efficiency) / avg_efficiency * 100):.1f}%',
                        'recommendation': 'Consider pump speed optimization or maintenance'
                    })
                
                # Power optimization
                avg_power = statistics.mean(power_consumptions)
                if avg_power > 500:  # Assuming 500W as baseline
                    optimization_opportunities.append({
                        'type': 'power_optimization',
                        'description': f'Average power consumption is {avg_power:.0f}W',
                        'recommendation': 'Consider variable speed drives or pump scheduling'
                    })
        
        # Temperature optimization
        temperatures = []
        for point in data_points:
            if 'system_temp' in point.get('data', {}):
                try:
                    temp = float(point['data']['system_temp'])
                    temperatures.append(temp)
                except (ValueError, TypeError):
                    continue
        
        if temperatures:
            avg_temp = statistics.mean(temperatures)
            if avg_temp > 40:  # High operating temperature
                optimization_opportunities.append({
                    'type': 'thermal_optimization',
                    'description': f'Average operating temperature is {avg_temp:.1f}°C',
                    'recommendation': 'Improve cooling or reduce operating load'
                })
        
        overall_efficiency_score = min(100, avg_efficiency * 1000) if 'avg_efficiency' in locals() else 50
        
        return {
            'efficiency_score': overall_efficiency_score,
            'efficiency_metrics': efficiency_metrics,
            'optimization_opportunities': optimization_opportunities,
            'estimated_savings': f'{len(optimization_opportunities) * 10}%' if optimization_opportunities else '0%',
            'confidence': min(0.9, len(data_points) / 30.0)
        }
    
    def _generate_recommendations(self, analysis_results: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on analysis results"""
        recommendations = []
        
        # Anomaly-based recommendations
        if 'anomalies' in analysis_results:
            anomaly_count = analysis_results.get('anomaly_count', 0)
            if anomaly_count > 0:
                recommendations.append(f"⚠️ {anomaly_count} anomalies detected - investigate immediately")
                
                for anomaly in analysis_results['anomalies'][:3]:  # Top 3 anomalies
                    if anomaly['severity'] == 'high':
                        recommendations.append(f"🔴 Critical: {anomaly['metric']} value {anomaly['value']} is outside normal range")
        
        # Maintenance recommendations
        if 'maintenance_indicators' in analysis_results:
            for indicator in analysis_results['maintenance_indicators']:
                if indicator['severity'] == 'high':
                    recommendations.append(f"🔧 Urgent maintenance: {indicator['description']}")
                elif indicator['severity'] == 'medium':
                    recommendations.append(f"⚙️ Schedule maintenance: {indicator['description']}")
        
        # Efficiency recommendations
        if 'optimization_opportunities' in analysis_results:
            for opportunity in analysis_results['optimization_opportunities'][:2]:  # Top 2 opportunities
                recommendations.append(f"💡 Optimization: {opportunity['recommendation']}")
        
        # General recommendations
        if not recommendations:
            recommendations.append("✅ System operating normally - continue monitoring")
        
        return recommendations
    
    async def _analyze_device_data(self, device_id: str, data_point: Dict[str, Any]):
        """Background task to analyze incoming device data"""
        try:
            # Get recent data for analysis
            recent_data = self.historical_data[device_id][-20:] if len(self.historical_data[device_id]) >= 20 else self.historical_data[device_id]
            
            if len(recent_data) >= 5:
                # Perform anomaly detection
                analysis_request = AnalysisRequest(
                    device_id=device_id,
                    data_points=recent_data,
                    analysis_type="anomaly_detection"
                )
                
                results = self._detect_anomalies(device_id, recent_data)
                
                # Update device health score based on anomalies
                anomaly_count = results.get('anomaly_count', 0)
                if device_id in self.devices:
                    if anomaly_count == 0:
                        self.devices[device_id].health_score = min(100.0, self.devices[device_id].health_score + 1)
                    else:
                        self.devices[device_id].health_score = max(0.0, self.devices[device_id].health_score - anomaly_count * 5)
                    
                    # Update alerts
                    if anomaly_count > 0:
                        alert_msg = f"{anomaly_count} anomalies detected"
                        if alert_msg not in self.devices[device_id].alerts:
                            self.devices[device_id].alerts.append(alert_msg)
                    else:
                        self.devices[device_id].alerts = [a for a in self.devices[device_id].alerts if 'anomalies' not in a]
                    
                    # Keep only recent alerts
                    self.devices[device_id].alerts = self.devices[device_id].alerts[-5:]
            
        except Exception as e:
            logger.error(f"❌ Error in background analysis for {device_id}: {e}")
    
    def run_server(self, host: str = "0.0.0.0", port: int = 8000):
        """Run the MCP server"""
        logger.info("🤖 Starting Smart Factory MCP Server...")
        logger.info(f"🌐 Server will be available at http://{host}:{port}")
        logger.info("📊 AI Analytics Features:")
        logger.info("   - Real-time anomaly detection")
        logger.info("   - Predictive maintenance analysis")
        logger.info("   - Efficiency optimization")
        logger.info("   - Device health monitoring")
        logger.info("✅ MCP Server ready for AI-powered industrial automation!")
        
        uvicorn.run(self.app, host=host, port=port, log_level="info")

def main():
    """Main entry point"""
    print("🤖 Smart Factory Lite - MCP Server with AI Integration")
    print("=" * 60)
    
    server = SmartFactoryMCPServer()
    
    try:
        server.run_server()
    except KeyboardInterrupt:
        print("\n🛑 MCP Server stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
