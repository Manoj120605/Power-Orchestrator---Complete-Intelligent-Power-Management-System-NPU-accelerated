"""
NPU Model Manager
Trains lightweight models, exports to ONNX, compiles for NPU via OpenVINO
"""

import logging
import os
import time
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

from backend.config import MODELS_DIR, npu_settings
from backend.npu.detector import get_openvino_core, is_npu_available, is_openvino_available

logger = logging.getLogger(__name__)

# Optional dependencies
_SKLEARN_OK = False
_SKL2ONNX_OK = False

try:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    _SKLEARN_OK = True
except ImportError:
    pass

try:
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType
    _SKL2ONNX_OK = True
except ImportError:
    pass


class ModelManager:
    """Manages ML model lifecycle: train → ONNX export → NPU compile → inference."""

    USAGE_MODEL_PATH = MODELS_DIR / "usage_predictor.onnx"
    THERMAL_MODEL_PATH = MODELS_DIR / "thermal_predictor.onnx"
    NUM_FEATURES = 15  # number of input features

    def __init__(self):
        self._usage_sklearn = None       # sklearn RandomForest (fallback)
        self._thermal_sklearn = None
        self._scaler = StandardScaler() if _SKLEARN_OK else None

        self._usage_compiled = None      # OpenVINO compiled model
        self._thermal_compiled = None

        self._device: str = "CPU"        # inference device (NPU or CPU)
        self._model_accuracy: Dict[str, float] = {}
        self._inference_latency: Dict[str, float] = {"npu": 0, "cpu": 0}
        self._trained: bool = False

    # ── Public API ───────────────────────────────────────────────────────

    def initialize(self):
        """Initialize models — load existing ONNX or train from scratch."""
        # Determine best device
        if is_npu_available():
            self._device = "NPU"
            logger.info("Intel NPU detected — will compile models for NPU")
        elif is_openvino_available():
            self._device = "CPU"
            logger.info("NPU not available — using OpenVINO CPU inference")
        else:
            self._device = "sklearn"
            logger.info("OpenVINO not available — using sklearn direct inference")

        # Try loading existing ONNX models
        if is_openvino_available() and self.USAGE_MODEL_PATH.exists():
            self._load_onnx_models()
        else:
            # Train initial models with synthetic data
            self._train_with_synthetic_data()

    def predict_usage(self, features: np.ndarray) -> Tuple[float, float]:
        """Predict CPU and memory usage from feature vector.
        Returns (predicted_cpu, predicted_memory)."""
        features = np.array(features, dtype=np.float32).reshape(1, -1)

        if self._scaler and self._trained:
            features = self._scaler.transform(features)

        cpu_pred = self._infer("usage", features)
        mem_pred = self._infer("thermal", features)

        return (
            float(np.clip(cpu_pred, 0, 100)),
            float(np.clip(mem_pred, 0, 100)),
        )

    def retrain(self, X: np.ndarray, y_cpu: np.ndarray, y_mem: np.ndarray):
        """Retrain models with new data."""
        if not _SKLEARN_OK or len(X) < 10:
            return

        logger.info(f"Retraining models with {len(X)} samples...")

        if self._scaler:
            X_scaled = self._scaler.fit_transform(X)
        else:
            X_scaled = X

        # Train usage predictor
        self._usage_sklearn = RandomForestRegressor(n_estimators=50, max_depth=10, random_state=42)
        self._usage_sklearn.fit(X_scaled, y_cpu)
        self._model_accuracy["cpu"] = round(self._usage_sklearn.score(X_scaled, y_cpu), 3)

        # Train thermal/memory predictor
        self._thermal_sklearn = RandomForestRegressor(n_estimators=30, max_depth=8, random_state=42)
        self._thermal_sklearn.fit(X_scaled, y_mem)
        self._model_accuracy["memory"] = round(self._thermal_sklearn.score(X_scaled, y_mem), 3)

        self._trained = True

        # Export to ONNX and compile for device
        if _SKL2ONNX_OK:
            self._export_and_compile()

        logger.info(f"Models retrained — accuracy: {self._model_accuracy}")

    def get_info(self) -> Dict:
        """Return model manager status."""
        return {
            "trained": self._trained,
            "device": self._device,
            "accuracy": self._model_accuracy,
            "inference_latency": self._inference_latency,
            "onnx_models": {
                "usage": self.USAGE_MODEL_PATH.exists(),
                "thermal": self.THERMAL_MODEL_PATH.exists(),
            },
            "sklearn_available": _SKLEARN_OK,
            "onnx_export_available": _SKL2ONNX_OK,
        }

    def benchmark(self) -> Dict:
        """Run NPU vs CPU inference benchmark."""
        if not self._trained:
            return {"error": "Models not trained yet"}

        sample = np.random.rand(1, self.NUM_FEATURES).astype(np.float32)
        n_runs = 50

        results = {}

        # CPU benchmark
        cpu_times = []
        for _ in range(n_runs):
            start = time.perf_counter()
            self._infer("usage", sample)
            cpu_times.append((time.perf_counter() - start) * 1000)
        results["cpu_avg_ms"] = round(np.mean(cpu_times), 3)
        results["cpu_p99_ms"] = round(np.percentile(cpu_times, 99), 3)

        # If NPU compiled model exists, benchmark it too
        if self._usage_compiled and self._device == "NPU":
            npu_times = []
            for _ in range(n_runs):
                start = time.perf_counter()
                self._usage_compiled([sample])
                npu_times.append((time.perf_counter() - start) * 1000)
            results["npu_avg_ms"] = round(np.mean(npu_times), 3)
            results["npu_p99_ms"] = round(np.percentile(npu_times, 99), 3)
            results["speedup"] = round(results["cpu_avg_ms"] / max(results["npu_avg_ms"], 0.001), 2)
        else:
            results["npu_avg_ms"] = None
            results["speedup"] = None

        self._inference_latency = {
            "cpu": results["cpu_avg_ms"],
            "npu": results.get("npu_avg_ms", 0),
        }

        return results

    # ── Private ──────────────────────────────────────────────────────────

    def _train_with_synthetic_data(self):
        """Train initial models with synthetic data for demo purposes."""
        if not _SKLEARN_OK:
            logger.warning("sklearn not available — cannot train models")
            return

        n = 500
        np.random.seed(42)

        X = np.random.rand(n, self.NUM_FEATURES).astype(np.float32)

        # Synthesize realistic target values
        # hour_of_day and cpu tend to correlate
        hour_factor = X[:, 0]  # hour (0-1 normalized)
        weekday_factor = X[:, 1]  # weekday (0-1)
        base_cpu = 20 + 40 * hour_factor + 15 * X[:, 4] + np.random.randn(n) * 5
        base_mem = 30 + 25 * hour_factor + 10 * X[:, 5] + np.random.randn(n) * 4

        y_cpu = np.clip(base_cpu, 0, 100)
        y_mem = np.clip(base_mem, 0, 100)

        self.retrain(X, y_cpu, y_mem)

    def _infer(self, model_type: str, features: np.ndarray) -> float:
        """Run inference on the best available backend."""
        start = time.perf_counter()

        compiled = self._usage_compiled if model_type == "usage" else self._thermal_compiled
        sklearn = self._usage_sklearn if model_type == "usage" else self._thermal_sklearn

        result = 50.0  # default

        if compiled is not None:
            try:
                output = compiled([features.astype(np.float32)])
                result = float(output[0].flatten()[0])
                elapsed = (time.perf_counter() - start) * 1000
                self._inference_latency[self._device.lower()] = round(elapsed, 3)
                return result
            except Exception as e:
                logger.debug(f"Compiled model inference failed: {e}")

        if sklearn is not None:
            try:
                result = float(sklearn.predict(features)[0])
                elapsed = (time.perf_counter() - start) * 1000
                self._inference_latency["cpu"] = round(elapsed, 3)
            except Exception as e:
                logger.debug(f"sklearn inference failed: {e}")

        return result

    def _export_and_compile(self):
        """Export sklearn models to ONNX and compile for target device."""
        if not _SKL2ONNX_OK or not self._usage_sklearn:
            return

        try:
            input_type = [("features", FloatTensorType([None, self.NUM_FEATURES]))]

            # Export usage model
            onnx_usage = convert_sklearn(self._usage_sklearn, initial_types=input_type)
            with open(self.USAGE_MODEL_PATH, "wb") as f:
                f.write(onnx_usage.SerializeToString())

            # Export thermal model
            if self._thermal_sklearn:
                onnx_thermal = convert_sklearn(self._thermal_sklearn, initial_types=input_type)
                with open(self.THERMAL_MODEL_PATH, "wb") as f:
                    f.write(onnx_thermal.SerializeToString())

            logger.info(f"ONNX models exported to {MODELS_DIR}")

            # Compile for target device
            self._compile_for_device()

        except Exception as e:
            logger.warning(f"ONNX export failed: {e}")

    def _compile_for_device(self):
        """Compile ONNX models for NPU (or CPU) via OpenVINO."""
        core = get_openvino_core()
        if not core:
            return

        try:
            if self.USAGE_MODEL_PATH.exists():
                model = core.read_model(str(self.USAGE_MODEL_PATH))
                self._usage_compiled = core.compile_model(model, self._device)
                logger.info(f"Usage model compiled for {self._device}")

            if self.THERMAL_MODEL_PATH.exists():
                model = core.read_model(str(self.THERMAL_MODEL_PATH))
                self._thermal_compiled = core.compile_model(model, self._device)
                logger.info(f"Thermal model compiled for {self._device}")

        except Exception as e:
            logger.warning(f"Model compilation for {self._device} failed: {e}")
            if self._device == "NPU":
                logger.info("Falling back to CPU compilation")
                self._device = "CPU"
                self._compile_for_device()

    def _load_onnx_models(self):
        """Load existing ONNX models and compile for device."""
        logger.info("Loading existing ONNX models...")
        self._compile_for_device()
        self._trained = True
