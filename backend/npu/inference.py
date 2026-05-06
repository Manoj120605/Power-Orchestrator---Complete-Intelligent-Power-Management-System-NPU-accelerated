"""
NPU Inference Pipeline
Feature extraction → prediction → result interpretation
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import numpy as np

from backend.npu.detector import is_npu_available, get_npu_info
from backend.npu.model_manager import ModelManager

logger = logging.getLogger(__name__)


class InferencePipeline:
    """End-to-end NPU inference pipeline for power management predictions."""

    def __init__(self):
        self.model_manager = ModelManager()
        self._prediction_cache: Dict[str, Dict] = {}
        self._training_buffer: List[Dict] = []
        self._buffer_max = 500

    def initialize(self):
        """Initialize the inference pipeline."""
        self.model_manager.initialize()
        logger.info("Inference pipeline initialized")

    def predict_system_load(self, current_state: Dict, minutes_ahead: int = 15) -> Dict:
        """Predict system load N minutes into the future."""
        features = self._extract_features(current_state, minutes_ahead)
        cpu_pred, mem_pred = self.model_manager.predict_usage(features)

        confidence = self.model_manager.get_info()["accuracy"].get("cpu", 0.5)

        return {
            "timestamp": (datetime.now() + timedelta(minutes=minutes_ahead)).isoformat(),
            "minutes_ahead": minutes_ahead,
            "predicted_cpu": round(cpu_pred, 1),
            "predicted_memory": round(mem_pred, 1),
            "confidence": round(confidence, 3),
            "high_load": cpu_pred > 70,
            "thermal_risk": cpu_pred > 80,
            "method": f"ml_{self.model_manager._device.lower()}",
        }

    def predict_timeline(self, current_state: Dict) -> List[Dict]:
        """Generate predictions for multiple time horizons."""
        return [
            self.predict_system_load(current_state, m)
            for m in [5, 10, 15, 30, 60]
        ]

    def add_observation(self, state: Dict):
        """Record a new observation for continuous learning."""
        self._training_buffer.append({
            "features": self._extract_features(state, 0),
            "cpu": state.get("cpu_percent", 50),
            "memory": state.get("memory_percent", 50),
        })

        # Retrain when buffer is full
        if len(self._training_buffer) >= self._buffer_max:
            self._retrain()

    def get_npu_status(self) -> Dict:
        """Return comprehensive NPU + model status."""
        npu = get_npu_info()
        model = self.model_manager.get_info()
        return {
            "npu": npu,
            "model": model,
        }

    def run_benchmark(self) -> Dict:
        """Run NPU vs CPU benchmark."""
        return self.model_manager.benchmark()

    # ── Feature Extraction ───────────────────────────────────────────────

    def _extract_features(self, state: Dict, minutes_ahead: int = 0) -> np.ndarray:
        """Extract a 15-dimensional feature vector from system state."""
        now = datetime.now() + timedelta(minutes=minutes_ahead)

        features = [
            # Time features (4)
            now.hour / 24.0,
            now.weekday() / 6.0,
            float(9 <= now.hour <= 17),     # business hours
            float(now.weekday() < 5),        # weekday

            # Resource features (3)
            state.get("cpu_percent", 50) / 100.0,
            state.get("memory_percent", 50) / 100.0,
            state.get("disk_percent", 50) / 100.0,

            # App type features — one-hot (5)
            float(state.get("app_type") == "gaming"),
            float(state.get("app_type") == "video_editing"),
            float(state.get("app_type") == "3d_rendering"),
            float(state.get("app_type") == "streaming"),
            float(state.get("app_type") == "development"),

            # Power features (3)
            float(state.get("power_source", "AC") == "AC"),
            state.get("battery_percent", 100) / 100.0,
            state.get("temperature", 50) / 100.0,
        ]

        return np.array(features, dtype=np.float32)

    def _retrain(self):
        """Retrain models from training buffer."""
        if len(self._training_buffer) < 50:
            return

        X = np.array([d["features"] for d in self._training_buffer], dtype=np.float32)
        y_cpu = np.array([d["cpu"] for d in self._training_buffer], dtype=np.float32)
        y_mem = np.array([d["memory"] for d in self._training_buffer], dtype=np.float32)

        self.model_manager.retrain(X, y_cpu, y_mem)
        self._training_buffer.clear()
        logger.info("Models retrained with live data")
