"""
Thermal Monitor Module
Temperature monitoring via WMI (Windows) with fallback heuristics
"""

import logging
import random
import time
from datetime import datetime
from typing import Dict, List, Optional

from backend.config import thermal

logger = logging.getLogger(__name__)

# Try to import WMI — only available on Windows
_WMI_AVAILABLE = False
try:
    import wmi as wmi_module
    _WMI_AVAILABLE = True
except ImportError:
    logger.info("WMI not available — using simulated temperature data")


class ThermalMonitor:
    """Monitors CPU/GPU temperatures and manages cooling profiles."""

    def __init__(self):
        self._cpu_temp: float = 45.0
        self._gpu_temp: float = 40.0
        self._temp_history: List[float] = []
        self._cooling_profile: str = "balanced"
        self._last_update: Optional[datetime] = None
        self._alerts: List[Dict] = []
        self._wmi_conn = None

        if _WMI_AVAILABLE:
            try:
                self._wmi_conn = wmi_module.WMI(namespace=r"root\wmi")
            except Exception as e:
                logger.warning(f"WMI thermal namespace unavailable: {e}")

    def get_temperatures(self) -> Dict:
        """Read current temperatures."""
        self._read_temps()
        self._last_update = datetime.now()

        # Determine thermal status
        status = self._thermal_status(self._cpu_temp)

        # Keep history for charts (max 60 points)
        self._temp_history.append(self._cpu_temp)
        if len(self._temp_history) > 60:
            self._temp_history = self._temp_history[-60:]

        # Check for alerts
        self._check_alerts()

        return {
            "timestamp": self._last_update.isoformat(),
            "cpu_temp": round(self._cpu_temp, 1),
            "gpu_temp": round(self._gpu_temp, 1),
            "status": status,
            "cooling_profile": self._cooling_profile,
            "history": [round(t, 1) for t in self._temp_history],
            "thresholds": {
                "low": thermal.LOW_TEMP,
                "medium": thermal.MEDIUM_TEMP,
                "high": thermal.HIGH_TEMP,
                "critical": thermal.CRITICAL_TEMP,
            },
            "alerts": self._alerts[-5:],  # last 5 alerts
        }

    def set_cooling_profile(self, profile: str) -> bool:
        """Switch cooling profile."""
        if profile in thermal.COOLING_PROFILES:
            self._cooling_profile = profile
            logger.info(f"Cooling profile set to: {profile}")
            return True
        return False

    def get_cooling_profile(self) -> Dict:
        """Return current cooling profile details."""
        return {
            "active": self._cooling_profile,
            "config": thermal.COOLING_PROFILES.get(self._cooling_profile, {}),
            "available": list(thermal.COOLING_PROFILES.keys()),
        }

    # ── Private ──────────────────────────────────────────────────────────

    def _read_temps(self):
        """Read temperatures from WMI or fall back to simulation."""
        if self._wmi_conn:
            try:
                zones = self._wmi_conn.MSAcpi_ThermalZoneTemperature()
                if zones:
                    # Convert from tenths of Kelvin to Celsius
                    self._cpu_temp = zones[0].CurrentTemperature / 10.0 - 273.15
                    if len(zones) > 1:
                        self._gpu_temp = zones[1].CurrentTemperature / 10.0 - 273.15
                    return
            except Exception as e:
                logger.debug(f"WMI temperature read failed: {e}")

        # Fallback: simulate realistic temperatures
        self._simulate_temps()

    def _simulate_temps(self):
        """Generate realistic simulated temperatures based on CPU usage."""
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0)
        except Exception:
            cpu = 30.0

        # CPU temp correlates with load: base 38°C + load contribution + noise
        target_cpu = 38.0 + (cpu * 0.55) + random.uniform(-2, 2)
        # Smooth transition
        self._cpu_temp = self._cpu_temp * 0.7 + target_cpu * 0.3
        self._cpu_temp = max(30, min(100, self._cpu_temp))

        # GPU slightly lower than CPU in idle, higher under load
        target_gpu = 35.0 + (cpu * 0.4) + random.uniform(-3, 3)
        self._gpu_temp = self._gpu_temp * 0.7 + target_gpu * 0.3
        self._gpu_temp = max(28, min(100, self._gpu_temp))

    def _thermal_status(self, temp: float) -> str:
        """Classify temperature into a status level."""
        if temp >= thermal.CRITICAL_TEMP:
            return "critical"
        elif temp >= thermal.HIGH_TEMP:
            return "high"
        elif temp >= thermal.MEDIUM_TEMP:
            return "medium"
        elif temp >= thermal.LOW_TEMP:
            return "warm"
        return "cool"

    def _check_alerts(self):
        """Generate thermal alerts when thresholds are crossed."""
        now = datetime.now().isoformat()
        if self._cpu_temp >= thermal.CRITICAL_TEMP:
            self._alerts.append({
                "time": now, "level": "critical",
                "message": f"CPU temperature critical: {self._cpu_temp:.1f}°C",
            })
        elif self._cpu_temp >= thermal.HIGH_TEMP:
            self._alerts.append({
                "time": now, "level": "warning",
                "message": f"CPU temperature high: {self._cpu_temp:.1f}°C",
            })

        # Keep only recent alerts
        if len(self._alerts) > 50:
            self._alerts = self._alerts[-50:]
