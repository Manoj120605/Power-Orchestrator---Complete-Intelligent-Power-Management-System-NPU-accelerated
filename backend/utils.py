"""
Utility Functions for Power Orchestrator
Logging setup, admin checks, system helpers
"""

import ctypes
import logging
import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from backend.config import app_settings, LOGS_DIR


def setup_logging() -> logging.Logger:
    """Configure structured logging with file + console handlers."""
    log_file = LOGS_DIR / "power_orchestrator.log"

    logging.basicConfig(
        level=getattr(logging, app_settings.LOG_LEVEL, logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(
                open(sys.stdout.fileno(), mode='w', encoding='utf-8', errors='replace', closefd=False)
            ),
        ],
    )

    logger = logging.getLogger("PowerOrchestrator")
    logger.info(f"Logging initialized - level={app_settings.LOG_LEVEL}, file={log_file}")
    return logger


def is_admin() -> bool:
    """Check if running with Administrator privileges (Windows)."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def get_system_info() -> dict:
    """Return a summary of the host system."""
    import psutil

    boot = datetime.fromtimestamp(psutil.boot_time())
    return {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu_count_logical": psutil.cpu_count(logical=True),
        "cpu_count_physical": psutil.cpu_count(logical=False),
        "memory_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
        "boot_time": boot.isoformat(),
        "uptime_hours": round((datetime.now() - boot).total_seconds() / 3600, 1),
    }


def run_shell(command: str, timeout: int = 30) -> dict:
    """Run a shell command and return structured result."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "ok": result.returncode == 0,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "code": result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "Timed out", "code": -1}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": str(e), "code": -1}


def format_bytes(n: int) -> str:
    """Human-readable byte size."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024.0:
            return f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} PB"


def format_duration(seconds: float) -> str:
    """Human-readable duration."""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        return f"{seconds / 60:.0f}m"
    else:
        return f"{seconds / 3600:.1f}h"
