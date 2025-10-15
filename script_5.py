# Fix the utils.py file with proper indentation
utils_content = '''"""
Utility Functions for Power Orchestrator
Common helper functions and utilities
"""

import logging
import os
import sys
import ctypes
import platform
import psutil
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import subprocess

from config import *

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Ensure log directory exists
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging initialized. Level: {LOG_LEVEL}")

def is_admin():
    """Check if running with administrator privileges"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def ensure_admin_rights():
    """Ensure the application is running with admin rights"""
    if not is_admin():
        # Re-run the program with admin privileges
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
        return False
    return True

def get_system_info():
    """Get comprehensive system information"""
    info = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "cpu_count": psutil.cpu_count(),
        "memory_total": psutil.virtual_memory().total,
        "boot_time": datetime.fromtimestamp(psutil.boot_time()),
    }
    
    # Add NPU detection
    info["npu_available"] = detect_npu()
    
    return info

def detect_npu():
    """Detect if NPU is available on the system"""
    try:
        # Try to import NPU library
        import intel_npu_acceleration_library as npu_lib
        return True
    except ImportError:
        return False

def get_running_processes():
    """Get list of currently running processes"""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'create_time']):
        try:
            processes.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return processes

def get_system_metrics():
    """Get current system performance metrics"""
    try:
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu_usage": cpu_usage,
            "memory_usage": memory.percent,
            "memory_available": memory.available,
            "memory_total": memory.total,
            "disk_usage": disk.percent,
            "disk_free": disk.free,
            "disk_total": disk.total,
        }
        
        # Add network statistics
        network = psutil.net_io_counters()
        metrics.update({
            "network_bytes_sent": network.bytes_sent,
            "network_bytes_recv": network.bytes_recv,
            "network_packets_sent": network.packets_sent,
            "network_packets_recv": network.packets_recv,
        })
        
        # Add battery information if available
        try:
            battery = psutil.sensors_battery()
            if battery:
                metrics.update({
                    "battery_percent": battery.percent,
                    "battery_plugged": battery.power_plugged,
                    "battery_time_left": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None
                })
        except:
            pass
        
        # Add temperature information (Windows-specific)
        metrics["temperatures"] = get_system_temperatures()
        
        return metrics
    
    except Exception as e:
        logging.getLogger(__name__).error(f"Error getting system metrics: {e}")
        return None

def get_system_temperatures():
    """Get system temperature information (Windows-specific)"""
    temperatures = {}
    
    try:
        # Try using WMI for temperature data
        import wmi
        c = wmi.WMI(namespace=r"root\\wmi")
        temperature_info = c.MSAcpi_ThermalZoneTemperature()
        
        for i, temp in enumerate(temperature_info):
            # Convert from tenths of Kelvin to Celsius
            temp_celsius = temp.CurrentTemperature / 10 - 273.15
            temperatures[f"thermal_zone_{i}"] = temp_celsius
            
    except Exception as e:
        # Fallback: try OpenHardwareMonitor if available
        try:
            temperatures = get_ohm_temperatures()
        except:
            logging.getLogger(__name__).warning(f"Could not get temperature data: {e}")
            temperatures = {"cpu": None, "gpu": None}
    
    return temperatures

def create_database_tables():
    """Create SQLite database tables for user patterns"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # User behavior patterns table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                hour INTEGER,
                day_of_week INTEGER,
                application_type TEXT,
                cpu_usage REAL,
                memory_usage REAL,
                duration_minutes INTEGER,
                power_mode TEXT
            )
        """)
        
        # System metrics history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metrics_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                cpu_usage REAL,
                memory_usage REAL,
                disk_usage REAL,
                temperature REAL,
                power_source TEXT,
                battery_level INTEGER,
                active_processes TEXT
            )
        """)
        
        conn.commit()
        conn.close()
        return True
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Error creating database tables: {e}")
        return False

# Initialize database on import
create_database_tables()
'''

with open("power_orchestrator/utils.py", "w") as f:
    f.write(utils_content)

print("Utils.py created successfully!")