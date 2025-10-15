# Create utils.py with utility functions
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

def get_ohm_temperatures():
    """Get temperatures using OpenHardwareMonitor"""
    temperatures = {}
    try:
        import wmi
        w = wmi.WMI(namespace="root\\OpenHardwareMonitor")
        sensors = w.Sensor()
        
        for sensor in sensors:
            if sensor.SensorType == 'Temperature':
                if 'CPU' in sensor.Name:
                    temperatures['cpu'] = sensor.Value
                elif 'GPU' in sensor.Name:
                    temperatures['gpu'] = sensor.Value
                    
    except Exception as e:
        logging.getLogger(__name__).debug(f"OpenHardwareMonitor not available: {e}")
        
    return temperatures

def run_command(command, shell=True, timeout=30):
    """Run a system command and return the result"""
    try:
        result = subprocess.run(
            command,
            shell=shell,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": "Command timed out",
            "returncode": -1
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "returncode": -1
        }

def get_power_scheme():
    """Get current Windows power scheme"""
    result = run_command("powercfg /getactivescheme")
    if result["success"]:
        output = result["stdout"]
        if "Power Scheme GUID" in output:
            guid = output.split("(")[1].split(")")[0]
            for name, scheme_guid in WINDOWS_POWER_SCHEMES.items():
                if guid.lower() == scheme_guid.lower():
                    return name
    return "UNKNOWN"

def set_power_scheme(scheme_name):
    """Set Windows power scheme"""
    guid = WINDOWS_POWER_SCHEMES.get(scheme_name)
    if not guid:
        return False
    
    result = run_command(f"powercfg /setactive {guid}")
    return result["success"]

def get_gpu_info():
    """Get GPU information"""
    gpu_info = []
    
    try:
        # Try using nvidia-ml-py for NVIDIA GPUs
        try:
            import pynvml
            pynvml.nvmlInit()
            device_count = pynvml.nvmlDeviceGetCount()
            
            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                name = pynvml.nvmlDeviceGetName(handle).decode()
                memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                power_draw = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                
                gpu_info.append({
                    "index": i,
                    "name": name,
                    "memory_total": memory_info.total,
                    "memory_used": memory_info.used,
                    "memory_free": memory_info.free,
                    "temperature": temperature,
                    "power_draw": power_draw,
                    "vendor": "NVIDIA"
                })
                
        except ImportError:
            logging.getLogger(__name__).debug("pynvml not available")
        
        # Try WMI for general GPU info
        try:
            import wmi
            c = wmi.WMI()
            for gpu in c.Win32_VideoController():
                if gpu.Name and "Microsoft" not in gpu.Name:
                    gpu_info.append({
                        "name": gpu.Name,
                        "driver_version": gpu.DriverVersion,
                        "video_memory": gpu.AdapterRAM,
                        "vendor": "Unknown"
                    })
        except:
            pass
            
    except Exception as e:
        logging.getLogger(__name__).error(f"Error getting GPU info: {e}")
    
    return gpu_info

def save_json_data(data, filepath):
    """Save data to JSON file"""
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        return True
    except Exception as e:
        logging.getLogger(__name__).error(f"Error saving JSON data: {e}")
        return False

def load_json_data(filepath):
    """Load data from JSON file"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except Exception as e:
        logging.getLogger(__name__).error(f"Error loading JSON data: {e}")
        return None

def create_database_tables():
    """Create SQLite database tables for user patterns"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # User behavior patterns table
        cursor.execute('''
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
        ''')
        
        # System metrics history table
        cursor.execute('''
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
        ''')
        
        # Power profile changes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS power_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                from_profile TEXT,
                to_profile TEXT,
                reason TEXT,
                automatic BOOLEAN
            )
        ''')
        
        conn.commit()
        conn.close()
        return True
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Error creating database tables: {e}")
        return False

def log_user_pattern(hour, day_of_week, app_type, cpu_usage, memory_usage, duration, power_mode):
    """Log user behavior pattern to database"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO user_patterns 
            (hour, day_of_week, application_type, cpu_usage, memory_usage, duration_minutes, power_mode)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (hour, day_of_week, app_type, cpu_usage, memory_usage, duration, power_mode))
        
        conn.commit()
        conn.close()
        return True
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Error logging user pattern: {e}")
        return False

def get_user_patterns(days_back=30):
    """Get user behavior patterns from database"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        start_date = (datetime.now() - timedelta(days=days_back)).isoformat()
        
        cursor.execute('''
            SELECT * FROM user_patterns 
            WHERE timestamp > ? 
            ORDER BY timestamp DESC
        ''', (start_date,))
        
        columns = [description[0] for description in cursor.description]
        patterns = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return patterns
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Error getting user patterns: {e}")
        return []

def format_bytes(bytes_value):
    """Format bytes to human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.2f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.2f} PB"

def format_duration(seconds):
    """Format duration in seconds to human readable format"""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.0f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"

def validate_config():
    """Validate configuration settings"""
    errors = []
    
    # Check required directories
    if not DATA_DIR.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    if not MODELS_DIR.exists():
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    if not LOGS_DIR.exists():
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Check power profile settings
    for profile_name, profile_config in POWER_PROFILES.items():
        if "cpu_max_frequency" not in profile_config:
            errors.append(f"Missing cpu_max_frequency in profile {profile_name}")
    
    # Check thermal settings
    if THERMAL_SETTINGS["LOW_TEMP_THRESHOLD"] >= THERMAL_SETTINGS["HIGH_TEMP_THRESHOLD"]:
        errors.append("Invalid thermal thresholds")
    
    return errors

# Initialize database on import
create_database_tables()
'''

with open("power_orchestrator/utils.py", "w") as f:
    f.write(utils_content)

print("Utils.py created successfully!")