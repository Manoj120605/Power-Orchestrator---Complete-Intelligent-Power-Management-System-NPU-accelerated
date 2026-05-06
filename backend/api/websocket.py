"""
WebSocket Handler
Real-time metric streaming to the dashboard
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Set

from fastapi import WebSocket, WebSocketDisconnect

from backend.config import monitoring

logger = logging.getLogger(__name__)

# Active WebSocket connections
_connections: Set[WebSocket] = set()

# Component references (set by main.py)
_process_monitor = None
_thermal_monitor = None
_power_manager = None
_inference_pipeline = None
_optimizer = None


def set_components(process_mon, thermal_mon, power_mgr, inference, optimizer):
    """Inject component references."""
    global _process_monitor, _thermal_monitor, _power_manager, _inference_pipeline, _optimizer
    _process_monitor = process_mon
    _thermal_monitor = thermal_mon
    _power_manager = power_mgr
    _inference_pipeline = inference
    _optimizer = optimizer


async def websocket_endpoint(websocket: WebSocket):
    """Handle individual WebSocket connection."""
    await websocket.accept()
    _connections.add(websocket)
    logger.info(f"WebSocket connected — {len(_connections)} active")

    try:
        while True:
            # Keep the connection alive; listen for client messages
            data = await websocket.receive_text()
            # Client can send "ping" to keep alive
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.debug(f"WebSocket error: {e}")
    finally:
        _connections.discard(websocket)
        logger.info(f"WebSocket disconnected — {len(_connections)} active")


async def broadcast_loop():
    """Background task: broadcast system state to all WebSocket clients."""
    while True:
        try:
            if _connections and _process_monitor:
                payload = _build_payload()
                message = json.dumps(payload, default=str)

                # Broadcast to all connected clients
                disconnected = set()
                for ws in _connections:
                    try:
                        await ws.send_text(message)
                    except Exception:
                        disconnected.add(ws)

                # Clean up disconnected clients
                for ws in disconnected:
                    _connections.discard(ws)

        except Exception as e:
            logger.error(f"Broadcast error: {e}")

        await asyncio.sleep(monitoring.WEBSOCKET_INTERVAL)


def _build_payload() -> dict:
    """Build the real-time data payload."""
    metrics = _process_monitor.get_metrics()
    temps = _thermal_monitor.get_temperatures()
    power_status = _power_manager.get_status()
    processes = _process_monitor.get_top_processes()
    health = _process_monitor.get_health_score()
    detected = _process_monitor.detect_applications()
    npu_status = _inference_pipeline.get_npu_status()

    # Quick prediction
    state = {
        "cpu_percent": metrics["cpu"]["percent"],
        "memory_percent": metrics["memory"]["percent"],
        "disk_percent": metrics["disk"]["percent"],
        "temperature": temps["cpu_temp"],
        "power_source": metrics["battery"]["power_source"],
        "battery_percent": metrics["battery"]["percent"],
        "app_type": next(iter(detected), "general"),
    }
    prediction = _inference_pipeline.predict_system_load(state)

    return {
        "type": "state_update",
        "timestamp": datetime.now().isoformat(),
        "metrics": metrics,
        "thermal": temps,
        "power": power_status,
        "processes": processes,
        "health_score": health,
        "detected_apps": detected,
        "prediction": prediction,
        "npu": npu_status,
        "connections": len(_connections),
    }
