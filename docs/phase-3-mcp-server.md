# Phase 3: The AI Contextualizer - MCP Server Concept

## 🎯 Objective

Introduce the concept of an MCP (Model Context Protocol) server by creating a Python application that subscribes to raw MQTT data, contextualizes it (e.g., adds human-readable status, flags anomalies), and makes it available for AI integration.

## 📋 Prerequisites

- Completed Phase 1 (PLC Simulator running)
- Completed Phase 2 (Edge Gateway publishing to MQTT)
- Python 3.8+ installed
- Understanding of REST APIs and JSON

##  Understanding MCP (Model Context Protocol)

MCP is a protocol that enables Large Language Models (LLMs) and AI systems to access and interact with external data sources and tools in a standardized way. Think of it as a bridge between AI agents and real-world systems.

### Key Concepts:
- **Context**: Providing relevant, real-time data to AI models
- **Tools**: Standardized interfaces for AI to interact with systems
- **Resources**: Structured data that AI can query and understand
- **Prompts**: Templates that help AI understand data context

##  Technologies Used

- **Language**: Python
- **Libraries**: paho-mqtt, Flask, SQLite
- **APIs**: REST endpoints for AI integration
- **Data Processing**: Real-time contextualization and anomaly detection

##  Step-by-Step Instructions

### Step 1: Install Dependencies

```bash
cd phase-3-mcp
pip install -r requirements.txt
```

### Step 2: Create the MCP Server Implementation

Create the main MCP contextualizer:

```python
# mcp_contextualizer.py
import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request
import json
import threading
import time
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import statistics

@dataclass
class SensorReading:
    timestamp: float
    pump_status: int
    pump_temperature: float
    device_id: str
    location: str
    
@dataclass
class Alert:
    id: str
    timestamp: float
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    message: str
    data: Dict[str, Any]
    acknowledged: bool = False

class DataStore:
    """Simple SQLite-based data storage for historical data and alerts"""
    
    def __init__(self, db_path: str = "mcp_data.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Sensor readings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                pump_status INTEGER,
                pump_temperature REAL,
                device_id TEXT,
                location TEXT
            )
        ''')
        
        # Alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY,
                timestamp REAL,
                severity TEXT,
                message TEXT,
                data TEXT,
                acknowledged BOOLEAN DEFAULT FALSE
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def store_reading(self, reading: SensorReading):
        """Store a sensor reading"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO sensor_readings 
            (timestamp, pump_status, pump_temperature, device_id, location)
            VALUES (?, ?, ?, ?, ?)
        ''', (reading.timestamp, reading.pump_status, reading.pump_temperature, 
              reading.device_id, reading.location))
        
        conn.commit()
        conn.close()
    
    def get_recent_readings(self, hours: int = 24) -> List[SensorReading]:
        """Get readings from the last N hours"""
        cutoff_time = time.time() - (hours * 3600)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, pump_status, pump_temperature, device_id, location
            FROM sensor_readings 
            WHERE timestamp > ?
            ORDER BY timestamp DESC
        ''', (cutoff_time,))
        
        readings = []
        for row in cursor.fetchall():
            readings.append(SensorReading(*row))
        
        conn.close()
        return readings
    
    def store_alert(self, alert: Alert):
        """Store an alert"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO alerts 
            (id, timestamp, severity, message, data, acknowledged)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (alert.id, alert.timestamp, alert.severity, alert.message, 
              json.dumps(alert.data), alert.acknowledged))
        
        conn.commit()
        conn.close()
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all unacknowledged alerts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, timestamp, severity, message, data, acknowledged
            FROM alerts 
            WHERE acknowledged = FALSE
            ORDER BY timestamp DESC
        ''')
        
        alerts = []
        for row in cursor.fetchall():
            alert_data = json.loads(row[4])
            alerts.append(Alert(row[0], row[1], row[2], row[3], alert_data, row[5]))
        
        conn.close()
        return alerts

class MCPContextualizer:
    """Main MCP server for contextualizing IoT data"""
    
    def __init__(self, mqtt_broker="127.0.0.1", mqtt_port=1883):
        # Configuration
        self.mqtt_broker = mqtt_broker
        self.mqtt_port = mqtt_port
        self.mqtt_topic_data = "factory/pump/data"
        
        # Components
        self.data_store = DataStore()
        self.app = Flask(__name__)
        self.setup_logging()
        
        # State management
        self.current_data = {}
        self.last_update_time = 0
        self.running = False
        
        # Analysis thresholds
        self.temperature_thresholds = {
            'low': 15.0,
            'normal_min': 20.0,
            'normal_max': 35.0,
            'high': 40.0,
            'critical': 50.0
        }
        
        # Setup components
        self.setup_mqtt_client()
        self.setup_flask_routes()
    
    def setup_logging(self):
        """Configure logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_mqtt_client(self):
        """Setup MQTT client for subscribing to data"""
        self.mqtt_client = mqtt.Client("mcp_contextualizer")
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_message = self._on_mqtt_message
        
    def setup_flask_routes(self):
        """Setup Flask API routes"""
        
        @self.app.route('/mcp/status', methods=['GET'])
        def get_status():
            """Get MCP server status"""
            return jsonify({
                'status': 'running' if self.running else 'stopped',
                'last_data_received': self.last_update_time,
                'mqtt_connected': self.mqtt_client.is_connected() if hasattr(self.mqtt_client, 'is_connected') else False,
                'total_readings': len(self.data_store.get_recent_readings(24))
            })
        
        @self.app.route('/mcp/current', methods=['GET'])
        def get_current_data():
            """Get current contextualized pump data"""
            if not self.current_data:
                return jsonify({'error': 'No data received yet'}), 404
            
            # Generate contextualized response
            contextualized = self._contextualize_current_data()
            return jsonify(contextualized)
        
        @self.app.route('/mcp/history', methods=['GET'])
        def get_historical_data():
            """Get historical data with analysis"""
            hours = request.args.get('hours', 24, type=int)
            readings = self.data_store.get_recent_readings(hours)
            
            if not readings:
                return jsonify({'error': 'No historical data available'}), 404
            
            # Analyze historical data
            analysis = self._analyze_historical_data(readings)
            
            return jsonify({
                'period_hours': hours,
                'total_readings': len(readings),
                'analysis': analysis,
                'readings': [asdict(r) for r in readings[:50]]  # Limit to 50 recent readings
            })
        
        @self.app.route('/mcp/alerts', methods=['GET'])
        def get_alerts():
            """Get active alerts"""
            alerts = self.data_store.get_active_alerts()
            return jsonify({
                'active_alerts': len(alerts),
                'alerts': [asdict(alert) for alert in alerts]
            })
        
        @self.app.route('/mcp/alerts/<alert_id>/acknowledge', methods=['POST'])
        def acknowledge_alert(alert_id):
            """Acknowledge an alert"""
            # This would update the alert in the database
            self.logger.info(f"Alert {alert_id} acknowledged")
            return jsonify({'status': 'acknowledged'})
        
        @self.app.route('/mcp/insights', methods=['GET'])
        def get_insights():
            """Get AI-ready insights and recommendations"""
            if not self.current_data:
                return jsonify({'error': 'No data available for insights'}), 404
            
            insights = self._generate_insights()
            return jsonify(insights)
        
        @self.app.route('/mcp/tools/pump_status', methods=['GET'])
        def get_pump_status_tool():
            """MCP Tool: Get current pump operational status"""
            if not self.current_data:
                return jsonify({'error': 'No pump data available'}), 404
            
            status = self.current_data.get('pump_status', 0)
            temp = self.current_data.get('pump_temperature', 0)
            
            return jsonify({
                'tool': 'pump_status',
                'result': {
                    'status': 'OPERATIONAL' if status == 1 else 'STOPPED',
                    'status_code': status,
                    'temperature': temp,
                    'temperature_status': self._get_temperature_status(temp),
                    'timestamp': self.current_data.get('timestamp_iso'),
                    'location': self.current_data.get('location')
                }
            })
        
        @self.app.route('/mcp/tools/temperature_analysis', methods=['GET'])
        def get_temperature_analysis_tool():
            """MCP Tool: Analyze temperature trends"""
            readings = self.data_store.get_recent_readings(2)  # Last 2 hours
            
            if len(readings) < 2:
                return jsonify({'error': 'Insufficient data for temperature analysis'}), 404
            
            temps = [r.pump_temperature for r in readings]
            
            return jsonify({
                'tool': 'temperature_analysis',
                'result': {
                    'current_temperature': temps[0],
                    'average_temperature': round(statistics.mean(temps), 2),
                    'min_temperature': min(temps),
                    'max_temperature': max(temps),
                    'trend': self._calculate_temperature_trend(temps),
                    'readings_analyzed': len(temps),
                    'time_period': '2 hours'
                }
            })
    
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            self.logger.info("MCP Contextualizer: Connected to MQTT broker!")
            client.subscribe(self.mqtt_topic_data)
            self.logger.info(f"Subscribed to topic: {self.mqtt_topic_data}")
        else:
            self.logger.error(f"Failed to connect to MQTT broker, return code {rc}")
    
    def _on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages"""
        try:
            payload = json.loads(msg.payload.decode())
            self.current_data = payload
            self.last_update_time = time.time()
            
            # Store in database
            reading = SensorReading(
                timestamp=payload.get('timestamp', time.time()),
                pump_status=payload.get('pump_status', 0),
                pump_temperature=payload.get('pump_temperature', 0),
                device_id=payload.get('device_id', 'unknown'),
                location=payload.get('location', 'unknown')
            )
            
            self.data_store.store_reading(reading)
            
            # Check for alerts
            self._check_for_alerts(reading)
            
            self.logger.info(f"Updated data: Status={reading.pump_status}, Temp={reading.pump_temperature}°C")
            
        except json.JSONDecodeError:
            self.logger.error(f"Error decoding JSON: {msg.payload.decode()}")
        except Exception as e:
            self.logger.error(f"Error processing MQTT message: {e}")
    
    def _contextualize_current_data(self) -> Dict[str, Any]:
        """Add context and intelligence to current data"""
        data = self.current_data.copy()
        
        # Add contextual status
        pump_status = data.get('pump_status', 0)
        data['contextual_status'] = 'OPERATIONAL' if pump_status == 1 else 'STOPPED'
        
        # Add temperature analysis
        temp = data.get('pump_temperature', 0)
        data['temperature_status'] = self._get_temperature_status(temp)
        
        # Add operational insights
        data['insights'] = self._generate_current_insights(data)
        
        # Add data freshness
        data['data_age_seconds'] = time.time() - self.last_update_time
        data['data_freshness'] = 'FRESH' if data['data_age_seconds'] < 30 else 'STALE'
        
        return data
    
    def _get_temperature_status(self, temperature: float) -> str:
        """Determine temperature status"""
        if temperature < self.temperature_thresholds['low']:
            return 'TOO_LOW'
        elif temperature < self.temperature_thresholds['normal_min']:
            return 'LOW'
        elif temperature <= self.temperature_thresholds['normal_max']:
            return 'NORMAL'
        elif temperature <= self.temperature_thresholds['high']:
            return 'HIGH'
        else:
            return 'CRITICAL'
    
    def _generate_current_insights(self, data: Dict[str, Any]) -> List[str]:
        """Generate insights for current data"""
        insights = []
        
        pump_status = data.get('pump_status', 0)
        temp = data.get('pump_temperature', 0)
        temp_status = self._get_temperature_status(temp)
        
        if pump_status == 0:
            insights.append("Pump is currently stopped - verify if this is intentional")
        
        if temp_status == 'HIGH':
            insights.append(f"Temperature is elevated at {temp}°C - monitor for overheating")
        elif temp_status == 'CRITICAL':
            insights.append(f"CRITICAL: Temperature is dangerously high at {temp}°C - immediate action required")
        elif temp_status == 'TOO_LOW' and pump_status == 1:
            insights.append(f"Unusual: Pump is running but temperature is low at {temp}°C")
        
        # Add operational recommendations
        if pump_status == 1 and temp_status == 'NORMAL':
            insights.append("Pump operating within normal parameters")
        
        return insights
    
    def _analyze_historical_data(self, readings: List[SensorReading]) -> Dict[str, Any]:
        """Analyze historical data for trends and patterns"""
        if not readings:
            return {}
        
        # Calculate statistics
        temps = [r.pump_temperature for r in readings]
        status_changes = self._count_status_changes(readings)
        
        analysis = {
            'temperature_stats': {
                'average': round(statistics.mean(temps), 2),
                'min': min(temps),
                'max': max(temps),
                'std_dev': round(statistics.stdev(temps) if len(temps) > 1 else 0, 2)
            },
            'operational_stats': {
                'total_readings': len(readings),
                'status_changes': status_changes,
                'uptime_percentage': self._calculate_uptime(readings)
            },
            'trends': {
                'temperature_trend': self._calculate_temperature_trend(temps),
                'stability': 'STABLE' if statistics.stdev(temps) < 5 else 'VARIABLE'
            }
        }
        
        return analysis
    
    def _count_status_changes(self, readings: List[SensorReading]) -> int:
        """Count how many times the pump status changed"""
        if len(readings) < 2:
            return 0
        
        changes = 0
        last_status = readings[0].pump_status
        
        for reading in readings[1:]:
            if reading.pump_status != last_status:
                changes += 1
                last_status = reading.pump_status
        
        return changes
    
    def _calculate_uptime(self, readings: List[SensorReading]) -> float:
        """Calculate pump uptime percentage"""
        if not readings:
            return 0
        
        on_readings = sum(1 for r in readings if r.pump_status == 1)
        return round((on_readings / len(readings)) * 100, 2)
    
    def _calculate_temperature_trend(self, temperatures: List[float]) -> str:
        """Calculate temperature trend"""
        if len(temperatures) < 3:
            return 'INSUFFICIENT_DATA'
        
        # Simple trend analysis - compare recent vs older values
        recent = statistics.mean(temperatures[:len(temperatures)//3])
        older = statistics.mean(temperatures[len(temperatures)//3:])
        
        diff = recent - older
        
        if abs(diff) < 1:
            return 'STABLE'
        elif diff > 0:
            return 'RISING'
        else:
            return 'FALLING'
    
    def _check_for_alerts(self, reading: SensorReading):
        """Check if the reading should trigger any alerts"""
        alerts = []
        
        # Temperature alerts
        temp_status = self._get_temperature_status(reading.pump_temperature)
        
        if temp_status == 'CRITICAL':
            alert = Alert(
                id=f"temp_critical_{int(reading.timestamp)}",
                timestamp=reading.timestamp,
                severity='CRITICAL',
                message=f"Critical temperature detected: {reading.pump_temperature}°C",
                data={'temperature': reading.pump_temperature, 'device_id': reading.device_id}
            )
            alerts.append(alert)
        elif temp_status == 'HIGH':
            alert = Alert(
                id=f"temp_high_{int(reading.timestamp)}",
                timestamp=reading.timestamp,
                severity='HIGH',
                message=f"High temperature warning: {reading.pump_temperature}°C",
                data={'temperature': reading.pump_temperature, 'device_id': reading.device_id}
            )
            alerts.append(alert)
        
        # Store alerts
        for alert in alerts:
            self.data_store.store_alert(alert)
            self.logger.warning(f"Alert generated: {alert.message}")
    
    def _generate_insights(self) -> Dict[str, Any]:
        """Generate AI-ready insights and recommendations"""
        current = self._contextualize_current_data()
        recent_readings = self.data_store.get_recent_readings(4)  # Last 4 hours
        alerts = self.data_store.get_active_alerts()
        
        insights = {
            'summary': self._generate_summary(current, recent_readings, alerts),
            'recommendations': self._generate_recommendations(current, recent_readings, alerts),
            'risk_assessment': self._assess_risk(current, recent_readings, alerts),
            'next_actions': self._suggest_next_actions(current, recent_readings, alerts)
        }
        
        return insights
    
    def _generate_summary(self, current: Dict, readings: List, alerts: List) -> str:
        """Generate a human-readable summary"""
        pump_status = current.get('contextual_status', 'UNKNOWN')
        temp = current.get('pump_temperature', 0)
        temp_status = current.get('temperature_status', 'UNKNOWN')
        
        summary = f"Pump is currently {pump_status} with temperature at {temp}°C ({temp_status}). "
        
        if alerts:
            summary += f"There are {len(alerts)} active alerts requiring attention. "
        else:
            summary += "No active alerts. "
        
        if readings:
            uptime = self._calculate_uptime(readings)
            summary += f"Recent uptime: {uptime}%."
        
        return summary
    
    def _generate_recommendations(self, current: Dict, readings: List, alerts: List) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        temp_status = current.get('temperature_status', 'UNKNOWN')
        pump_status = current.get('pump_status', 0)
        
        if temp_status == 'CRITICAL':
            recommendations.append("IMMEDIATE: Shut down pump and investigate cooling system")
        elif temp_status == 'HIGH':
            recommendations.append("Monitor temperature closely and check cooling system")
        
        if pump_status == 0 and len(readings) > 0:
            recent_uptime = self._calculate_uptime(readings[:12])  # Last hour
            if recent_uptime < 50:
                recommendations.append("Investigate frequent pump shutdowns")
        
        if not recommendations:
            recommendations.append("Continue normal monitoring")
        
        return recommendations
    
    def _assess_risk(self, current: Dict, readings: List, alerts: List) -> str:
        """Assess overall risk level"""
        critical_alerts = [a for a in alerts if a.severity == 'CRITICAL']
        high_alerts = [a for a in alerts if a.severity == 'HIGH']
        
        if critical_alerts:
            return 'CRITICAL'
        elif high_alerts:
            return 'HIGH'
        elif current.get('temperature_status') in ['HIGH', 'TOO_LOW']:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _suggest_next_actions(self, current: Dict, readings: List, alerts: List) -> List[str]:
        """Suggest specific next actions"""
        actions = []
        
        if alerts:
            actions.append("Review and acknowledge active alerts")
        
        temp_status = current.get('temperature_status', 'UNKNOWN')
        if temp_status in ['HIGH', 'CRITICAL']:
            actions.append("Check cooling system and ventilation")
            actions.append("Verify pump load and operating conditions")
        
        if not readings or len(readings) < 10:
            actions.append("Allow more time for data collection to establish baselines")
        
        actions.append("Continue monitoring for 30 minutes")
        
        return actions
    
    def start_mqtt_loop(self):
        """Start MQTT client loop"""
        try:
            self.mqtt_client.connect(self.mqtt_broker, self.mqtt_port, 60)
            self.mqtt_client.loop_forever()
        except Exception as e:
            self.logger.error(f"MQTT connection error: {e}")
    
    def start(self):
        """Start the MCP server"""
        self.running = True
        self.logger.info("Starting MCP Contextualizer...")
        
        # Start MQTT client in a separate thread
        mqtt_thread = threading.Thread(target=self.start_mqtt_loop)
        mqtt_thread.daemon = True
        mqtt_thread.start()
        
        # Wait a moment for MQTT connection
        time.sleep(2)
        
        self.logger.info("MCP Contextualizer started successfully!")
        
        # Start Flask app
        self.app.run(host='0.0.0.0', port=5000, debug=False)

if __name__ == "__main__":
    contextualizer = MCPContextualizer()
    
    try:
        print("\n" + "="*60)
        print("MCP CONTEXTUALIZER RUNNING")
        print("="*60)
        print("MQTT Broker: 127.0.0.1:1883")
        print("Web API: http://localhost:5000")
        print("\nAvailable endpoints:")
        print("  GET  /mcp/status           - Server status")
        print("  GET  /mcp/current          - Current contextualized data")
        print("  GET  /mcp/history          - Historical analysis")
        print("  GET  /mcp/alerts           - Active alerts")
        print("  GET  /mcp/insights         - AI-ready insights")
        print("  GET  /mcp/tools/pump_status      - Pump status tool")
        print("  GET  /mcp/tools/temperature_analysis - Temperature analysis tool")
        print("\nPress Ctrl+C to stop...")
        print("="*60)
        
        contextualizer.start()
        
    except KeyboardInterrupt:
        print("\nShutting down MCP Contextualizer...")
```

### Step 3: Create Supporting Files

Create requirements and configuration:

```python
# requirements.txt
paho-mqtt>=1.6.0
flask>=2.3.0
sqlite3  # Built into Python
```

### Step 4: Test the MCP Server

Create a test client for the MCP API:

```python
# test_mcp_client.py
import requests
import json
import time
from datetime import datetime

class MCPTestClient:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
    
    def test_endpoint(self, endpoint: str, description: str):
        """Test a specific MCP endpoint"""
        try:
            response = requests.get(f"{self.base_url}{endpoint}")
            
            print(f"\n{'='*50}")
            print(f"Testing: {description}")
            print(f"Endpoint: {endpoint}")
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
                return True
            else:
                print(f"Error: {response.text}")
                return False
                
        except requests.exceptions.ConnectionError:
            print(f"❌ Could not connect to MCP server at {self.base_url}")
            return False
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def run_all_tests(self):
        """Run all MCP endpoint tests"""
        print("MCP Server Test Suite")
        print("====================")
        
        endpoints = [
            ("/mcp/status", "Server Status"),
            ("/mcp/current", "Current Contextualized Data"),
            ("/mcp/history?hours=1", "Historical Data (1 hour)"),
            ("/mcp/alerts", "Active Alerts"),
            ("/mcp/insights", "AI-Ready Insights"),
            ("/mcp/tools/pump_status", "Pump Status Tool"),
            ("/mcp/tools/temperature_analysis", "Temperature Analysis Tool")
        ]
        
        results = []
        for endpoint, description in endpoints:
            success = self.test_endpoint(endpoint, description)
            results.append((endpoint, success))
            time.sleep(1)  # Small delay between tests
        
        # Summary
        print(f"\n{'='*50}")
        print("TEST SUMMARY")
        print(f"{'='*50}")
        
        passed = sum(1 for _, success in results if success)
        total = len(results)
        
        for endpoint, success in results:
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"{status} {endpoint}")
        
        print(f"\nResults: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! MCP server is working correctly.")
        else:
            print("⚠️ Some tests failed. Check MCP server and data availability.")

if __name__ == "__main__":
    client = MCPTestClient()
    client.run_all_tests()
```

### Step 5: Running and Testing

1. **Ensure Prerequisites are Running**:
   - Phase 1: PLC Simulator
   - Phase 2: Edge Gateway
   - MQTT Broker

2. **Start the MCP Server**:
   ```bash
   cd phase-3-mcp
   python mcp_contextualizer.py
   ```

3. **Test the API**:
   ```bash
   python test_mcp_client.py
   ```

4. **Manual API Testing**:
   Open your browser and visit:
   - http://localhost:5000/mcp/status
   - http://localhost:5000/mcp/current
   - http://localhost:5000/mcp/insights

## 🎓 Learning Outcomes

After completing Phase 3, you will understand:

✅ **MCP Concepts**: Role of MCP in AI-industrial system integration  
✅ **Data Contextualization**: Adding intelligence to raw sensor data  
✅ **REST API Design**: Creating standardized interfaces for AI tools  
✅ **Real-time Analytics**: Processing streaming IoT data  
✅ **Alert Systems**: Automated anomaly detection and notification  
✅ **Historical Analysis**: Trend analysis and pattern recognition  
✅ **Database Integration**: Storing and querying time-series data

## 🔧 Troubleshooting

### Common Issues:

1. **No Data Available (404 errors)**
   - Ensure Edge Gateway is running and publishing data
   - Check MQTT broker connectivity
   - Verify topic names match between Edge Gateway and MCP server

2. **Database Errors**
   - Check file permissions for SQLite database
   - Ensure directory is writable

3. **Flask Port Already in Use**
   - Change port in the Flask app.run() call
   - Kill existing Flask processes

4. **MQTT Connection Issues**
   - Verify MQTT broker is running
   - Check firewall settings
   - Ensure topic subscriptions match

## 📊 Expected Output

When working correctly, you should see:

**MCP Server Console:**
```
MCP Contextualizer: Connected to MQTT broker!
Updated data: Status=1, Temp=27.3°C
Alert generated: High temperature warning: 41.2°C
```

**API Response Example:**
```json
{
  "contextual_status": "OPERATIONAL",
  "temperature_status": "NORMAL",
  "insights": [
    "Pump operating within normal parameters"
  ],
  "data_freshness": "FRESH"
}
```

## 🧠 Understanding MCP Integration

This implementation demonstrates key MCP concepts:

- **Tools**: Standardized functions (`/mcp/tools/*`) that AI can call
- **Resources**: Structured data access (`/mcp/current`, `/mcp/history`)
- **Context**: Rich, interpreted data instead of raw sensor values
- **Prompts**: Human-readable insights for AI understanding

## ➡️ Next Steps

With your MCP server providing intelligent context to your IoT data, proceed to **[Phase 4: Cloud Integration](../docs/phase-4-cloud-integration.md)** to scale your system with cloud storage, visualization, and advanced analytics.

---

**🎉 Outstanding!** You've created an intelligent middleware layer that transforms raw industrial data into AI-ready context. Your smart factory now has the foundation for advanced AI integration and decision-making!
