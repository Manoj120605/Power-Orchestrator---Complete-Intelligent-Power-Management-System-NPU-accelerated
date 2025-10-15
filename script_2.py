# Create config.py with comprehensive configuration settings
config_content = '''"""
Power Orchestrator Configuration
Comprehensive configuration for intelligent power management system
"""

import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
LOGS_DIR = PROJECT_ROOT / "logs"

# Create directories if they don't exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# Database configuration
DATABASE_PATH = DATA_DIR / "user_patterns.db"
THERMAL_PROFILES_PATH = DATA_DIR / "thermal_profiles.json"
POWER_PROFILES_PATH = DATA_DIR / "power_profiles.json"

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FILE = LOGS_DIR / "power_orchestrator.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Power Management Settings
POWER_PROFILES = {
    "ECO": {
        "name": "Eco Mode",
        "cpu_max_frequency": 50,
        "gpu_power_limit": 30,
        "display_brightness": 30,
        "network_throttle": True,
        "background_apps_limit": 5
    },
    "BALANCED": {
        "name": "Balanced Mode",
        "cpu_max_frequency": 80,
        "gpu_power_limit": 70,
        "display_brightness": 70,
        "network_throttle": False,
        "background_apps_limit": 15
    },
    "PERFORMANCE": {
        "name": "Performance Mode",
        "cpu_max_frequency": 100,
        "gpu_power_limit": 100,
        "display_brightness": 100,
        "network_throttle": False,
        "background_apps_limit": 50
    },
    "GAMING": {
        "name": "Gaming Mode",
        "cpu_max_frequency": 100,
        "gpu_power_limit": 100,
        "display_brightness": 80,
        "network_throttle": False,
        "background_apps_limit": 10,
        "priority_boost": True,
        "thermal_boost": True
    }
}

# Thermal Management Settings
THERMAL_SETTINGS = {
    "LOW_TEMP_THRESHOLD": 45,     # °C - Start monitoring
    "MEDIUM_TEMP_THRESHOLD": 65,  # °C - Increase cooling
    "HIGH_TEMP_THRESHOLD": 80,    # °C - Emergency cooling
    "CRITICAL_TEMP_THRESHOLD": 90, # °C - Immediate shutdown protection
    "COOLING_PROFILES": {
        "SILENT": {"fan_speed": 30, "aggressive_throttling": False},
        "NORMAL": {"fan_speed": 60, "aggressive_throttling": False},
        "PERFORMANCE": {"fan_speed": 80, "aggressive_throttling": False},
        "AGGRESSIVE": {"fan_speed": 100, "aggressive_throttling": True}
    }
}

# Process Monitoring Settings
MONITORING_SETTINGS = {
    "UPDATE_INTERVAL": 5,  # seconds
    "HIGH_CPU_THRESHOLD": 80,  # percentage
    "HIGH_MEMORY_THRESHOLD": 80,  # percentage
    "HIGH_DISK_THRESHOLD": 90,  # percentage
    "PROCESS_HISTORY_LIMIT": 1000,
    "IGNORED_PROCESSES": ["dwm.exe", "csrss.exe", "winlogon.exe"]
}

# Application Detection Patterns
APPLICATION_PATTERNS = {
    "GAMING": [
        "*.exe",  # Generic game executables
        "steam.exe", "steamwebhelper.exe",
        "origin.exe", "originwebhelperservice.exe",
        "uplay.exe", "ubisoft game launcher.exe",
        "epicgameslauncher.exe",
        "minecraft.exe", "javaw.exe",
        "csgo.exe", "dota2.exe", "pubg.exe",
        "fortnite.exe", "overwatch.exe",
        "rocketleague.exe", "fifa*.exe"
    ],
    "VIDEO_EDITING": [
        "adobe premiere pro.exe", "prproj.exe",
        "davinci resolve.exe", "resolve.exe",
        "vegas*.exe", "filmora.exe",
        "finalcutpro.exe", "avid media composer.exe"
    ],
    "3D_RENDERING": [
        "blender.exe", "maya.exe", "3dsmax.exe",
        "cinema4d.exe", "houdini.exe",
        "arnold.exe", "vray.exe", "octane.exe",
        "keyshot.exe", "fusion360.exe"
    ],
    "STREAMING": [
        "obs64.exe", "obs32.exe", "streamlabs obs.exe",
        "xsplit.exe", "nvidia broadcast.exe",
        "discord.exe", "zoom.exe", "teams.exe"
    ],
    "DEVELOPMENT": [
        "code.exe", "devenv.exe", "pycharm*.exe",
        "intellij*.exe", "eclipse.exe",
        "rider.exe", "datagrip.exe",
        "docker.exe", "python.exe", "node.exe"
    ]
}

# NPU Configuration
NPU_SETTINGS = {
    "MODEL_CACHE_SIZE": 512,  # MB
    "INFERENCE_TIMEOUT": 30,  # seconds
    "BATCH_SIZE": 16,
    "PRECISION": "INT8",  # INT8, FP16, FP32
    "ENABLE_QUANTIZATION": True,
    "MODEL_OPTIMIZATION_LEVEL": 2
}

# Predictive Engine Settings
PREDICTION_SETTINGS = {
    "LEARNING_RATE": 0.001,
    "PREDICTION_WINDOW": 30,  # minutes
    "HISTORY_WINDOW": 7,  # days
    "MIN_CONFIDENCE_THRESHOLD": 0.7,
    "PATTERN_UPDATE_INTERVAL": 3600,  # seconds (1 hour)
    "FEATURES": [
        "cpu_usage", "memory_usage", "disk_usage",
        "network_usage", "gpu_usage", "temperature",
        "time_of_day", "day_of_week", "active_applications"
    ]
}

# Performance Optimization Settings
OPTIMIZATION_SETTINGS = {
    "AUTO_OPTIMIZATION": True,
    "OPTIMIZATION_INTERVAL": 300,  # seconds (5 minutes)
    "PERFORMANCE_HISTORY_SIZE": 100,
    "ADAPTIVE_LEARNING": True,
    "USER_PREFERENCE_WEIGHT": 0.8
}

# System Resource Limits
RESOURCE_LIMITS = {
    "MAX_CPU_USAGE": 95,  # percentage
    "MAX_MEMORY_USAGE": 90,  # percentage
    "MAX_DISK_USAGE": 95,  # percentage
    "MAX_TEMPERATURE": 85,  # °C
    "MIN_BATTERY_LEVEL": 15,  # percentage
    "EMERGENCY_MODE_BATTERY": 5  # percentage
}

# Notification Settings
NOTIFICATION_SETTINGS = {
    "ENABLE_NOTIFICATIONS": True,
    "CRITICAL_ALERTS": True,
    "PERFORMANCE_ALERTS": True,
    "THERMAL_ALERTS": True,
    "PREDICTION_ALERTS": False,
    "ALERT_COOLDOWN": 300  # seconds
}

# Windows Power Schemes (GUIDs)
WINDOWS_POWER_SCHEMES = {
    "POWER_SAVER": "a1841308-3541-4fab-bc81-f71556f20b4a",
    "BALANCED": "381b4222-f694-41f0-9685-ff5bb260df2e", 
    "HIGH_PERFORMANCE": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
    "ULTIMATE_PERFORMANCE": "e9a42b02-d5df-448d-aa00-03f14749eb61"
}

# API Keys and External Services (if needed)
EXTERNAL_SERVICES = {
    "WEATHER_API_KEY": None,  # For weather-based predictions
    "TELEMETRY_ENDPOINT": None,  # For cloud analytics
    "UPDATE_SERVER": None  # For model updates
}

# Debug and Development Settings
DEBUG_SETTINGS = {
    "ENABLE_DEBUG": False,
    "VERBOSE_LOGGING": False,
    "PROFILING_ENABLED": False,
    "MOCK_NPU": False,  # Use CPU simulation when NPU unavailable
    "SIMULATION_MODE": False  # For testing without actual system changes
}

# Version Information
VERSION_INFO = {
    "VERSION": "1.0.0",
    "BUILD": "20251015",
    "AUTHOR": "AI Power Management Team",
    "LICENSE": "MIT"
}
'''

with open("power_orchestrator/config.py", "w") as f:
    f.write(config_content)

print("Config.py created successfully!")