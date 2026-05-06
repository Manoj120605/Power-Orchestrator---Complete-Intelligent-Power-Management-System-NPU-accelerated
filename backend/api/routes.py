"""
REST API Routes
FastAPI endpoints for the Power Orchestrator dashboard
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

# These will be set by main.py after component initialization
_process_monitor = None
_thermal_monitor = None
_power_manager = None
_inference_pipeline = None
_optimizer = None


class ProfileRequest(BaseModel):
    profile: str


class CoolingRequest(BaseModel):
    profile: str


def set_components(process_mon, thermal_mon, power_mgr, inference, optimizer):
    """Inject component references (called from main.py)."""
    global _process_monitor, _thermal_monitor, _power_manager, _inference_pipeline, _optimizer
    _process_monitor = process_mon
    _thermal_monitor = thermal_mon
    _power_manager = power_mgr
    _inference_pipeline = inference
    _optimizer = optimizer


# ── System Metrics ───────────────────────────────────────────────────────

@router.get("/metrics")
async def get_metrics():
    """Current system metrics (CPU, RAM, disk, network, battery)."""
    return _process_monitor.get_metrics()


@router.get("/processes")
async def get_processes():
    """Top processes by CPU usage."""
    return {
        "processes": _process_monitor.get_top_processes(),
        "detected_apps": _process_monitor.detect_applications(),
    }


@router.get("/health")
async def get_health():
    """System health score and component status."""
    return {
        "score": _process_monitor.get_health_score(),
        "optimizer": _optimizer.get_status() if _optimizer else {},
    }


# ── Thermal ──────────────────────────────────────────────────────────────

@router.get("/thermal")
async def get_thermal():
    """Temperature readings and cooling profile."""
    return _thermal_monitor.get_temperatures()


@router.post("/thermal/cooling")
async def set_cooling(req: CoolingRequest):
    """Switch cooling profile."""
    ok = _thermal_monitor.set_cooling_profile(req.profile)
    if not ok:
        raise HTTPException(400, f"Unknown cooling profile: {req.profile}")
    return {"ok": True, "profile": req.profile}


# ── Power Management ────────────────────────────────────────────────────

@router.get("/power")
async def get_power():
    """Power profile status, battery info, available profiles."""
    return _power_manager.get_status()


@router.post("/power/profile")
async def set_power_profile(req: ProfileRequest):
    """Switch power profile."""
    result = _power_manager.set_profile(req.profile)
    if not result.get("ok"):
        raise HTTPException(400, result.get("error", "Unknown error"))
    return result


# ── NPU / Predictions ───────────────────────────────────────────────────

@router.get("/npu/status")
async def get_npu_status():
    """NPU availability, model info, inference stats."""
    return _inference_pipeline.get_npu_status()


@router.get("/npu/benchmark")
async def run_npu_benchmark():
    """Run NPU vs CPU inference benchmark."""
    return _inference_pipeline.run_benchmark()


@router.get("/predictions")
async def get_predictions():
    """System load predictions for multiple time horizons."""
    metrics = _process_monitor.get_metrics()
    detected = _process_monitor.detect_applications()

    state = {
        "cpu_percent": metrics["cpu"]["percent"],
        "memory_percent": metrics["memory"]["percent"],
        "disk_percent": metrics["disk"]["percent"],
        "temperature": 50,
        "power_source": metrics["battery"]["power_source"],
        "battery_percent": metrics["battery"]["percent"],
        "app_type": next(iter(detected), "general"),
    }

    timeline = _inference_pipeline.predict_timeline(state)
    return {"predictions": timeline}


# ── Optimization ─────────────────────────────────────────────────────────

@router.post("/optimize")
async def trigger_optimization():
    """Manually trigger an optimization cycle."""
    if not _optimizer:
        raise HTTPException(500, "Optimizer not initialized")
    return _optimizer.optimize()
