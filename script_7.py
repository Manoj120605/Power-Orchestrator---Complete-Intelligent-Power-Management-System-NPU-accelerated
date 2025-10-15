# Create process_monitor.py - Process and application monitoring
process_monitor_content = '''"""
Process Monitor Module
Monitors running processes and application usage patterns
"""

import asyncio
import logging
import psutil
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict, deque

from config import *
from utils import get_running_processes, log_user_pattern

class ProcessMonitor:
    """Monitors system processes and application usage"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.active_processes = {}
        self.process_history = deque(maxlen=MONITORING_SETTINGS["PROCESS_HISTORY_LIMIT"])
        self.application_sessions = {}
        self.resource_usage_history = defaultdict(list)
        self.current_metrics = {}
        self.monitoring_active = False
        
    async def initialize(self):
        """Initialize the process monitor"""
        try:
            self.logger.info("Initializing Process Monitor...")
            
            # Get initial process snapshot
            await self.update_metrics()
            
            # Start monitoring
            self.monitoring_active = True
            
            self.logger.info("Process Monitor initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Process Monitor: {e}")
            return False
    
    def update_metrics(self):
        """Update system and process metrics"""
        try:
            current_time = datetime.now()
            
            # Get system-wide metrics
            cpu_usage = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            self.current_metrics = {
                "timestamp": current_time,
                "cpu_usage": cpu_usage,
                "memory_usage": memory.percent,
                "memory_total": memory.total,
                "memory_available": memory.available,
                "disk_usage": disk.percent,
                "disk_total": disk.total,
                "disk_free": disk.free,
            }
            
            # Get network statistics
            try:
                network = psutil.net_io_counters()
                self.current_metrics.update({
                    "network_bytes_sent": network.bytes_sent,
                    "network_bytes_recv": network.bytes_recv,
                    "network_packets_sent": network.packets_sent,
                    "network_packets_recv": network.packets_recv,
                })
            except Exception as e:
                self.logger.warning(f"Could not get network statistics: {e}")
            
            # Get detailed process information
            self._update_process_info()
            
            # Detect application usage patterns
            self._detect_application_patterns()
            
            # Store metrics in history
            self.process_history.append(self.current_metrics.copy())
            
            # Update resource usage history
            self._update_resource_history()
            
        except Exception as e:
            self.logger.error(f"Error updating metrics: {e}")
    
    def _update_process_info(self):
        """Update detailed process information"""
        try:
            current_processes = {}
            high_resource_processes = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 
                                          'create_time', 'status', 'num_threads']):
                try:
                    proc_info = proc.info
                    pid = proc_info['pid']
                    
                    # Skip system processes we don't care about
                    if proc_info['name'] in MONITORING_SETTINGS["IGNORED_PROCESSES"]:
                        continue
                    
                    # Enhanced process information
                    try:
                        proc_info.update({
                            'memory_info': proc.memory_info()._asdict(),
                            'connections': len(proc.connections()),
                            'cmdline': ' '.join(proc.cmdline()[:3]),  # First 3 command line args
                            'username': proc.username(),
                        })
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        pass
                    
                    current_processes[pid] = proc_info
                    
                    # Check for high resource usage
                    if (proc_info.get('cpu_percent', 0) > MONITORING_SETTINGS["HIGH_CPU_THRESHOLD"] or 
                        proc_info.get('memory_percent', 0) > MONITORING_SETTINGS["HIGH_MEMORY_THRESHOLD"]):
                        high_resource_processes.append(proc_info)
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
            
            # Update active processes
            self.active_processes = current_processes
            
            # Log high resource usage processes
            if high_resource_processes:
                self.logger.info(f"High resource usage detected: {len(high_resource_processes)} processes")
                for proc in high_resource_processes[:5]:  # Log top 5
                    self.logger.info(f"  {proc['name']}: CPU {proc.get('cpu_percent', 0):.1f}%, "
                                   f"Memory {proc.get('memory_percent', 0):.1f}%")
            
        except Exception as e:
            self.logger.error(f"Error updating process info: {e}")
    
    def _detect_application_patterns(self):
        """Detect and classify running applications"""
        try:
            current_time = datetime.now()
            detected_apps = {
                "GAMING": [],
                "VIDEO_EDITING": [],
                "3D_RENDERING": [],
                "STREAMING": [],
                "DEVELOPMENT": []
            }
            
            # Classify processes by application type
            for pid, proc_info in self.active_processes.items():
                process_name = proc_info.get('name', '').lower()
                
                for app_type, patterns in APPLICATION_PATTERNS.items():
                    for pattern in patterns:
                        pattern_clean = pattern.replace('*.exe', '').replace('.exe', '').lower()
                        if pattern_clean in process_name:
                            detected_apps[app_type].append({
                                'pid': pid,
                                'name': proc_info.get('name'),
                                'cpu_percent': proc_info.get('cpu_percent', 0),
                                'memory_percent': proc_info.get('memory_percent', 0)
                            })
                            break
            
            # Update application sessions
            for app_type, apps in detected_apps.items():
                if apps:
                    if app_type not in self.application_sessions:
                        self.application_sessions[app_type] = {
                            'start_time': current_time,
                            'last_seen': current_time,
                            'total_cpu_time': 0,
                            'total_memory_usage': 0,
                            'session_count': 1
                        }
                    else:
                        self.application_sessions[app_type]['last_seen'] = current_time
                        
                    # Update resource usage
                    total_cpu = sum(app['cpu_percent'] for app in apps)
                    total_memory = sum(app['memory_percent'] for app in apps)
                    
                    self.application_sessions[app_type]['total_cpu_time'] += total_cpu
                    self.application_sessions[app_type]['total_memory_usage'] += total_memory
            
            # Clean up old sessions (no activity for 5 minutes)
            cutoff_time = current_time - timedelta(minutes=5)
            expired_sessions = []
            
            for app_type, session in self.application_sessions.items():
                if session['last_seen'] < cutoff_time:
                    # Log the completed session
                    duration = (session['last_seen'] - session['start_time']).total_seconds() / 60
                    avg_cpu = session['total_cpu_time'] / max(duration, 1)
                    avg_memory = session['total_memory_usage'] / max(duration, 1)
                    
                    # Log to database for learning
                    log_user_pattern(
                        hour=session['start_time'].hour,
                        day_of_week=session['start_time'].weekday(),
                        app_type=app_type,
                        cpu_usage=avg_cpu,
                        memory_usage=avg_memory,
                        duration=int(duration),
                        power_mode="UNKNOWN"  # Will be filled by the orchestrator
                    )
                    
                    expired_sessions.append(app_type)
            
            # Remove expired sessions
            for app_type in expired_sessions:
                del self.application_sessions[app_type]
                self.logger.info(f"Completed {app_type} session logged")
            
        except Exception as e:
            self.logger.error(f"Error detecting application patterns: {e}")
    
    def _update_resource_history(self):
        """Update resource usage history for trend analysis"""
        try:
            current_time = datetime.now()
            
            # Store resource usage with timestamps
            self.resource_usage_history['cpu'].append({
                'timestamp': current_time,
                'value': self.current_metrics.get('cpu_usage', 0)
            })
            
            self.resource_usage_history['memory'].append({
                'timestamp': current_time,
                'value': self.current_metrics.get('memory_usage', 0)
            })
            
            self.resource_usage_history['disk'].append({
                'timestamp': current_time,
                'value': self.current_metrics.get('disk_usage', 0)
            })
            
            # Keep only recent history (last 24 hours)
            cutoff_time = current_time - timedelta(hours=24)
            for resource_type in self.resource_usage_history:
                self.resource_usage_history[resource_type] = [
                    entry for entry in self.resource_usage_history[resource_type]
                    if entry['timestamp'] > cutoff_time
                ]
                
        except Exception as e:
            self.logger.error(f"Error updating resource history: {e}")
    
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage"""
        return self.current_metrics.get('cpu_usage', 0)
    
    def get_memory_usage(self) -> float:
        """Get current memory usage percentage"""
        return self.current_metrics.get('memory_usage', 0)
    
    def get_disk_usage(self) -> float:
        """Get current disk usage percentage"""
        return self.current_metrics.get('disk_usage', 0)
    
    def get_active_processes(self) -> List[Dict]:
        """Get list of currently active processes"""
        return list(self.active_processes.values())
    
    def get_top_processes(self, metric: str = 'cpu_percent', limit: int = 10) -> List[Dict]:
        """Get top processes by specified metric"""
        try:
            processes = list(self.active_processes.values())
            sorted_processes = sorted(
                processes, 
                key=lambda x: x.get(metric, 0), 
                reverse=True
            )
            return sorted_processes[:limit]
        except Exception as e:
            self.logger.error(f"Error getting top processes: {e}")
            return []
    
    def get_application_sessions(self) -> Dict:
        """Get current application sessions"""
        return self.application_sessions.copy()
    
    def get_resource_trends(self, hours_back: int = 1) -> Dict:
        """Get resource usage trends"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            trends = {}
            
            for resource_type, history in self.resource_usage_history.items():
                recent_data = [
                    entry['value'] for entry in history
                    if entry['timestamp'] > cutoff_time
                ]
                
                if recent_data:
                    trends[resource_type] = {
                        'current': recent_data[-1],
                        'average': sum(recent_data) / len(recent_data),
                        'maximum': max(recent_data),
                        'minimum': min(recent_data),
                        'samples': len(recent_data)
                    }
                else:
                    trends[resource_type] = {
                        'current': 0, 'average': 0, 'maximum': 0, 'minimum': 0, 'samples': 0
                    }
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error getting resource trends: {e}")
            return {}
    
    def predict_resource_usage(self, minutes_ahead: int = 15) -> Dict:
        """Predict future resource usage based on trends"""
        try:
            trends = self.get_resource_trends(hours_back=2)
            predictions = {}
            
            for resource_type, trend_data in trends.items():
                current = trend_data['current']
                average = trend_data['average']
                
                # Simple prediction based on current trend
                if current > average * 1.2:
                    # Currently high, might stay high or decrease
                    predicted = current * 0.9
                elif current < average * 0.8:
                    # Currently low, might increase
                    predicted = current * 1.1
                else:
                    # Stable, predict slight variation
                    predicted = average
                
                predictions[resource_type] = max(0, min(100, predicted))
            
            return predictions
            
        except Exception as e:
            self.logger.error(f"Error predicting resource usage: {e}")
            return {}
    
    def detect_performance_issues(self) -> List[Dict]:
        """Detect potential performance issues"""
        issues = []
        
        try:
            # Check for sustained high CPU usage
            if self.current_metrics.get('cpu_usage', 0) > MONITORING_SETTINGS["HIGH_CPU_THRESHOLD"]:
                top_cpu_procs = self.get_top_processes('cpu_percent', 3)
                issues.append({
                    'type': 'high_cpu_usage',
                    'severity': 'warning',
                    'description': f"High CPU usage: {self.current_metrics['cpu_usage']:.1f}%",
                    'processes': top_cpu_procs
                })
            
            # Check for high memory usage
            if self.current_metrics.get('memory_usage', 0) > MONITORING_SETTINGS["HIGH_MEMORY_THRESHOLD"]:
                top_mem_procs = self.get_top_processes('memory_percent', 3)
                issues.append({
                    'type': 'high_memory_usage',
                    'severity': 'warning',
                    'description': f"High memory usage: {self.current_metrics['memory_usage']:.1f}%",
                    'processes': top_mem_procs
                })
            
            # Check for high disk usage
            if self.current_metrics.get('disk_usage', 0) > MONITORING_SETTINGS["HIGH_DISK_THRESHOLD"]:
                issues.append({
                    'type': 'high_disk_usage',
                    'severity': 'critical',
                    'description': f"High disk usage: {self.current_metrics['disk_usage']:.1f}%"
                })
            
            # Check for process count
            if len(self.active_processes) > 150:
                issues.append({
                    'type': 'high_process_count',
                    'severity': 'info',
                    'description': f"High process count: {len(self.active_processes)}"
                })
            
        except Exception as e:
            self.logger.error(f"Error detecting performance issues: {e}")
        
        return issues
    
    def get_system_health_score(self) -> float:
        """Calculate overall system health score (0-100)"""
        try:
            cpu_score = max(0, 100 - self.current_metrics.get('cpu_usage', 0))
            memory_score = max(0, 100 - self.current_metrics.get('memory_usage', 0))
            disk_score = max(0, 100 - self.current_metrics.get('disk_usage', 0))
            
            # Weighted average (CPU and memory are more important)
            health_score = (cpu_score * 0.4 + memory_score * 0.4 + disk_score * 0.2)
            
            return max(0, min(100, health_score))
            
        except Exception as e:
            self.logger.error(f"Error calculating health score: {e}")
            return 50.0  # Default neutral score
    
    def stop(self):
        """Stop the process monitor"""
        self.monitoring_active = False
        self.logger.info("Process Monitor stopped")
'''

with open("power_orchestrator/process_monitor.py", "w") as f:
    f.write(process_monitor_content)

print("Process_monitor.py created successfully!")