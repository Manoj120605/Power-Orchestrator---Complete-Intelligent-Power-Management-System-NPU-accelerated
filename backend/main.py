"""
Power Orchestrator — Main Application
FastAPI server serving both REST API and the static frontend dashboard
"""

import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import app_settings, FRONTEND_DIR
from backend.utils import setup_logging, get_system_info
from backend.process_monitor import ProcessMonitor
from backend.thermal_monitor import ThermalMonitor
from backend.power_manager import PowerManager
from backend.npu.inference import InferencePipeline
from backend.performance_optimizer import PerformanceOptimizer
from backend.api import routes, websocket

# ── Initialize components ────────────────────────────────────────────────

process_monitor = ProcessMonitor()
thermal_monitor = ThermalMonitor()
power_manager = PowerManager()
inference_pipeline = InferencePipeline()
optimizer = None  # initialized in lifespan


# ── Lifespan ─────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger = setup_logging()
    logger.info("=" * 60)
    logger.info(f"  {app_settings.APP_NAME} v{app_settings.VERSION}")
    logger.info("=" * 60)

    # Log system info
    sysinfo = get_system_info()
    logger.info(f"  Platform: {sysinfo['platform']}")
    logger.info(f"  CPU: {sysinfo['processor']} ({sysinfo['cpu_count_logical']} threads)")
    logger.info(f"  RAM: {sysinfo['memory_total_gb']} GB")
    logger.info(f"  Uptime: {sysinfo['uptime_hours']}h")

    # Initialize NPU inference pipeline
    inference_pipeline.initialize()

    # Initialize performance optimizer
    global optimizer
    optimizer = PerformanceOptimizer(
        process_monitor, thermal_monitor, power_manager, inference_pipeline
    )

    # Inject components into API layers
    routes.set_components(process_monitor, thermal_monitor, power_manager, inference_pipeline, optimizer)
    websocket.set_components(process_monitor, thermal_monitor, power_manager, inference_pipeline, optimizer)

    # Start background tasks
    ws_task = asyncio.create_task(websocket.broadcast_loop())
    opt_task = asyncio.create_task(_optimization_loop())

    logger.info(f"  Dashboard: http://{app_settings.HOST}:{app_settings.PORT}")
    logger.info("=" * 60)

    yield  # App is running

    # Shutdown
    ws_task.cancel()
    opt_task.cancel()
    logger.info("Power Orchestrator stopped.")


async def _optimization_loop():
    """Background optimization loop — runs every 30 seconds."""
    await asyncio.sleep(5)  # wait for initial data
    while True:
        try:
            if optimizer:
                result = optimizer.optimize()
                if result.get("switched"):
                    logging.getLogger(__name__).info(
                        f"Auto-switched to {result['profile']}: {result['reason']}"
                    )
        except Exception as e:
            logging.getLogger(__name__).error(f"Optimization error: {e}")
        await asyncio.sleep(30)


# ── FastAPI App ──────────────────────────────────────────────────────────

app = FastAPI(
    title=app_settings.APP_NAME,
    version=app_settings.VERSION,
    lifespan=lifespan,
)

# REST API routes
app.include_router(routes.router)

# WebSocket
app.add_api_websocket_route("/ws", websocket.websocket_endpoint)

# Serve frontend static files
app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")


@app.get("/")
async def serve_dashboard():
    """Serve the main dashboard page."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/favicon.ico")
async def favicon():
    """Serve favicon (returns 204 if not present)."""
    fav = FRONTEND_DIR / "assets" / "favicon.ico"
    if fav.exists():
        return FileResponse(str(fav))
    return FileResponse(str(FRONTEND_DIR / "index.html"), status_code=204)
