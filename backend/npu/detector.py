"""
NPU Hardware Detector
Detects Intel NPU via OpenVINO Runtime, falls back gracefully
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

_OV_AVAILABLE = False
_ov_core = None

try:
    from openvino.runtime import Core
    _ov_core = Core()
    _OV_AVAILABLE = True
    logger.info("OpenVINO Runtime loaded successfully")
except ImportError:
    logger.info("OpenVINO not installed — NPU features will use simulation mode")
except Exception as e:
    logger.warning(f"OpenVINO import error: {e}")


def is_openvino_available() -> bool:
    """Check if OpenVINO Runtime is available."""
    return _OV_AVAILABLE


def get_available_devices() -> List[str]:
    """Return list of available OpenVINO compute devices."""
    if not _OV_AVAILABLE or not _ov_core:
        return []
    try:
        return list(_ov_core.available_devices)
    except Exception as e:
        logger.error(f"Failed to enumerate devices: {e}")
        return []


def is_npu_available() -> bool:
    """Check if an Intel NPU device is available."""
    return "NPU" in get_available_devices()


def get_npu_info() -> Dict:
    """Return detailed NPU hardware information."""
    if not _OV_AVAILABLE or not _ov_core:
        return {
            "available": False,
            "openvino_installed": False,
            "reason": "OpenVINO Runtime not installed",
            "devices": [],
        }

    devices = get_available_devices()
    npu_present = "NPU" in devices

    info = {
        "available": npu_present,
        "openvino_installed": True,
        "devices": devices,
    }

    if npu_present:
        try:
            info["device_name"] = _ov_core.get_property("NPU", "FULL_DEVICE_NAME")
        except Exception:
            info["device_name"] = "Intel NPU"

        try:
            info["supported_properties"] = list(_ov_core.get_property("NPU", "SUPPORTED_PROPERTIES"))
        except Exception:
            info["supported_properties"] = []
    else:
        info["reason"] = "No NPU device found — available devices: " + ", ".join(devices) if devices else "No OpenVINO devices detected"
        # Check for CPU fallback
        info["cpu_fallback"] = "CPU" in devices

    return info


def get_openvino_core():
    """Return the OpenVINO Core instance (or None)."""
    return _ov_core
