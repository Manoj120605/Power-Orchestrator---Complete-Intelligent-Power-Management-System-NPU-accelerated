"""
Performance Optimizer Module
Coordinates power, thermal, and process management based on predictions
"""

import logging
from datetime import datetime
from typing import Dict, Optional

from backend.config import thermal, power
from backend.process_monitor import ProcessMonitor
from backend.thermal_monitor import ThermalMonitor
from backend.power_manager import PowerManager
from backend.npu.inference import InferencePipeline

logger = logging.getLogger(__name__)


class PerformanceOptimizer:
    """Orchestrates intelligent power management decisions."""

    def __init__(
        self,
        process_monitor: ProcessMonitor,
        thermal_monitor: ThermalMonitor,
        power_manager: PowerManager,
        inference_pipeline: InferencePipeline,
    ):
        self.process_mon = process_monitor
        self.thermal_mon = thermal_monitor
        self.power_mgr = power_manager
        self.inference = inference_pipeline

        self._last_optimization = datetime.now()
        self._optimization_count = 0
        self._current_strategy: str = "balanced"

    def optimize(self) -> Dict:
        """Run one optimization cycle."""
        metrics = self.process_mon.get_metrics()
        temps = self.thermal_mon.get_temperatures()
        detected_apps = self.process_mon.detect_applications()

        # Build current state for prediction
        state = {
            "cpu_percent": metrics["cpu"]["percent"],
            "memory_percent": metrics["memory"]["percent"],
            "disk_percent": metrics["disk"]["percent"],
            "temperature": temps["cpu_temp"],
            "power_source": metrics["battery"]["power_source"],
            "battery_percent": metrics["battery"]["percent"],
            "app_type": self._primary_app_type(detected_apps),
        }

        # Get prediction
        prediction = self.inference.predict_system_load(state, minutes_ahead=15)

        # Feed observation for continuous learning
        self.inference.add_observation(state)

        # Determine optimal profile
        recommended = self._determine_profile(state, prediction, detected_apps)

        # Auto-adjust cooling
        self._adjust_cooling(temps["cpu_temp"], recommended)

        # Apply power profile if different
        reason = self._build_reason(state, prediction, detected_apps)
        switch_result = self.power_mgr.auto_switch(recommended, reason)

        self._last_optimization = datetime.now()
        self._optimization_count += 1
        self._current_strategy = recommended

        return {
            "profile": recommended,
            "prediction": prediction,
            "switched": switch_result.get("changed", False),
            "reason": reason,
            "health_score": self.process_mon.get_health_score(),
            "optimization_count": self._optimization_count,
        }

    def get_status(self) -> Dict:
        """Return optimizer status."""
        return {
            "strategy": self._current_strategy,
            "last_optimization": self._last_optimization.isoformat(),
            "total_optimizations": self._optimization_count,
        }

    # ── Decision Logic ───────────────────────────────────────────────────

    def _determine_profile(self, state: Dict, prediction: Dict, apps: Dict) -> str:
        """Determine the optimal power profile."""
        temp = state["temperature"]
        cpu = state["cpu_percent"]
        battery = state["battery_percent"]
        plugged = state["power_source"] == "AC"

        # Emergency: critical temperature
        if temp >= thermal.CRITICAL_TEMP:
            return "ECO"

        # Emergency: very low battery
        if not plugged and battery < 10:
            return "ECO"

        # Gaming detected on AC
        if "gaming" in apps and plugged:
            return "GAMING"

        # Heavy workload detected on AC
        if ("3d_rendering" in apps or "video_editing" in apps) and plugged:
            return "PERFORMANCE"

        # Predictive: high load coming
        if prediction.get("high_load") and plugged:
            return "PERFORMANCE"

        # Current high CPU on AC
        if cpu > 80 and plugged:
            return "PERFORMANCE"

        # Battery saver
        if not plugged and battery < 30:
            return "ECO"

        # Light usage on battery
        if not plugged and cpu < 30:
            return "ECO"

        return "BALANCED"

    def _adjust_cooling(self, temp: float, profile: str):
        """Auto-adjust cooling profile based on temperature and power profile."""
        if profile == "GAMING":
            self.thermal_mon.set_cooling_profile("gaming")
        elif temp >= thermal.HIGH_TEMP:
            self.thermal_mon.set_cooling_profile("performance")
        elif profile == "ECO":
            self.thermal_mon.set_cooling_profile("silent")
        else:
            self.thermal_mon.set_cooling_profile("balanced")

    def _primary_app_type(self, detected: Dict) -> str:
        """Determine the primary application category."""
        priority = ["gaming", "3d_rendering", "video_editing", "streaming", "development", "browsers"]
        for cat in priority:
            if cat in detected:
                return cat
        return "general"

    def _build_reason(self, state: Dict, prediction: Dict, apps: Dict) -> str:
        """Build a human-readable reason for the optimization decision."""
        parts = []
        if state["temperature"] >= thermal.HIGH_TEMP:
            parts.append(f"high temp ({state['temperature']:.0f}°C)")
        if "gaming" in apps:
            parts.append("gaming detected")
        if prediction.get("high_load"):
            parts.append("high load predicted")
        if state["cpu_percent"] > 80:
            parts.append(f"CPU at {state['cpu_percent']:.0f}%")
        if state["power_source"] == "Battery" and state["battery_percent"] < 30:
            parts.append(f"battery low ({state['battery_percent']}%)")
        return "; ".join(parts) if parts else "routine optimization"
