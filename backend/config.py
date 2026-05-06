"""
Power Orchestrator Configuration
Pydantic-based settings with environment variable support
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

# ─── Base Paths ──────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"
FRONTEND_DIR = BASE_DIR / "frontend"
DATABASE_PATH = DATA_DIR / "user_patterns.db"

# Ensure directories exist
for d in [DATA_DIR, MODELS_DIR, LOGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


# ─── Application Settings ────────────────────────────────────────────────────

class AppSettings(BaseModel):
    """Core application settings"""
    APP_NAME: str = "Power Orchestrator"
    VERSION: str = "2.0.0"
    HOST: str = "127.0.0.1"
    PORT: int = int(os.getenv("PO_PORT", "8080"))
    DEBUG: bool = os.getenv("PO_DEBUG", "false").lower() == "true"
    LOG_LEVEL: str = os.getenv("PO_LOG_LEVEL", "INFO")


class MonitoringSettings(BaseModel):
    """Monitoring intervals and thresholds"""
    UPDATE_INTERVAL: float = 2.0          # seconds between metric updates
    WEBSOCKET_INTERVAL: float = 2.0       # seconds between WS broadcasts
    CHART_HISTORY_LENGTH: int = 60        # data points to keep for charts
    PROCESS_TOP_N: int = 15               # top N processes to track


class ThermalSettings(BaseModel):
    """Temperature thresholds (°C)"""
    LOW_TEMP: float = 45.0
    MEDIUM_TEMP: float = 65.0
    HIGH_TEMP: float = 80.0
    CRITICAL_TEMP: float = 95.0
    COOLING_PROFILES: Dict[str, Dict] = {
        "silent":      {"fan_target": 30, "max_temp": 80},
        "balanced":    {"fan_target": 50, "max_temp": 75},
        "performance": {"fan_target": 80, "max_temp": 90},
        "gaming":      {"fan_target": 100, "max_temp": 95},
    }


class PowerSettings(BaseModel):
    """Power management configuration"""
    PROFILES: Dict[str, Dict] = {
        "ECO": {
            "label": "Eco Saver",
            "cpu_max_percent": 60,
            "brightness": 40,
            "scheme_guid": "a1841308-3541-4fab-bc81-f71556f20b4a",
            "color": "#10B981",
        },
        "BALANCED": {
            "label": "Balanced",
            "cpu_max_percent": 85,
            "brightness": 70,
            "scheme_guid": "381b4222-f694-41f0-9685-ff5bb260df2e",
            "color": "#3B82F6",
        },
        "PERFORMANCE": {
            "label": "High Performance",
            "cpu_max_percent": 100,
            "brightness": 90,
            "scheme_guid": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
            "color": "#F59E0B",
        },
        "GAMING": {
            "label": "Gaming",
            "cpu_max_percent": 100,
            "brightness": 100,
            "scheme_guid": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
            "color": "#EF4444",
        },
    }


class NPUSettings(BaseModel):
    """NPU acceleration configuration"""
    ENABLED: bool = True
    PRECISION: str = "FP16"
    BATCH_SIZE: int = 1
    CACHE_DIR: str = str(MODELS_DIR / "npu_cache")
    FALLBACK_TO_CPU: bool = True
    MODEL_UPDATE_INTERVAL: int = 3600  # seconds


class ApplicationPatterns(BaseModel):
    """Known application detection patterns"""
    GAMING: List[str] = [
        "steam.exe", "epicgameslauncher.exe", "origin.exe", "battle.net.exe",
        "valorant.exe", "csgo.exe", "fortnite.exe", "gta5.exe", "minecraft.exe",
        "rocketleague.exe", "apex_legends.exe", "overwatch.exe", "dota2.exe",
        "leagueoflegends.exe", "pubg.exe",
    ]
    VIDEO_EDITING: List[str] = [
        "premiere pro.exe", "aftereffects.exe", "davinciresolve.exe",
        "filmora.exe", "vegas pro.exe", "hitfilm.exe",
    ]
    RENDERING_3D: List[str] = [
        "blender.exe", "3dsmax.exe", "maya.exe", "cinema4d.exe",
        "unity.exe", "unrealengine.exe",
    ]
    STREAMING: List[str] = [
        "obs64.exe", "obs32.exe", "streamlabs obs.exe", "xsplit.exe",
    ]
    DEVELOPMENT: List[str] = [
        "code.exe", "devenv.exe", "idea64.exe", "pycharm64.exe",
        "webstorm64.exe", "android studio.exe",
    ]
    BROWSERS: List[str] = [
        "chrome.exe", "firefox.exe", "msedge.exe", "opera.exe", "brave.exe",
    ]


# ─── Instantiate Settings ────────────────────────────────────────────────────

app_settings = AppSettings()
monitoring = MonitoringSettings()
thermal = ThermalSettings()
power = PowerSettings()
npu_settings = NPUSettings()
app_patterns = ApplicationPatterns()
