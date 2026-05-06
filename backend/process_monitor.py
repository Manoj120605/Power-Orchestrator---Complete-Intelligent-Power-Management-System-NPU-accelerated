"""
Process Monitor Module
Real-time process and system resource monitoring via psutil
"""

import logging
import time
from datetime import datetime
from typing import Dict, List, Optional

import psutil

from backend.config import monitoring, app_patterns

logger = logging.getLogger(__name__)


class ProcessMonitor:
    """Monitors system processes and resource usage in real time."""

    def __init__(self):
        self._cpu_history: List[float] = []
        self._mem_history: List[float] = []
        self._disk_history: List[float] = []
        self._net_prev = psutil.net_io_counters()
        self._net_prev_time = time.time()
        self._last_update: Optional[datetime] = None
        self._top_processes: List[Dict] = []
        self._detected_apps: Dict[str, List[str]] = {}

    # ── Public API ───────────────────────────────────────────────────────

    def get_metrics(self) -> Dict:
        """Return current system-wide metrics."""
        cpu = psutil.cpu_percent(interval=0)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("C:\\" if psutil.WINDOWS else "/")

        # Network throughput
        net = psutil.net_io_counters()
        now = time.time()
        dt = max(now - self._net_prev_time, 0.1)
        net_send_rate = (net.bytes_sent - self._net_prev.bytes_sent) / dt
        net_recv_rate = (net.bytes_recv - self._net_prev.bytes_recv) / dt
        self._net_prev = net
        self._net_prev_time = now

        # Battery
        battery_info = self._get_battery()

        # History (keep last N points for charts)
        max_len = monitoring.CHART_HISTORY_LENGTH
        self._cpu_history.append(cpu)
        self._mem_history.append(mem.percent)
        self._disk_history.append(disk.percent)
        if len(self._cpu_history) > max_len:
            self._cpu_history = self._cpu_history[-max_len:]
            self._mem_history = self._mem_history[-max_len:]
            self._disk_history = self._disk_history[-max_len:]

        self._last_update = datetime.now()

        return {
            "timestamp": self._last_update.isoformat(),
            "cpu": {
                "percent": cpu,
                "count_logical": psutil.cpu_count(logical=True),
                "count_physical": psutil.cpu_count(logical=False),
                "freq_current": getattr(psutil.cpu_freq(), "current", 0) if psutil.cpu_freq() else 0,
                "freq_max": getattr(psutil.cpu_freq(), "max", 0) if psutil.cpu_freq() else 0,
                "per_cpu": psutil.cpu_percent(percpu=True, interval=0),
                "history": self._cpu_history[-max_len:],
            },
            "memory": {
                "percent": mem.percent,
                "total_gb": round(mem.total / (1024 ** 3), 2),
                "used_gb": round(mem.used / (1024 ** 3), 2),
                "available_gb": round(mem.available / (1024 ** 3), 2),
                "history": self._mem_history[-max_len:],
            },
            "disk": {
                "percent": disk.percent,
                "total_gb": round(disk.total / (1024 ** 3), 2),
                "used_gb": round(disk.used / (1024 ** 3), 2),
                "free_gb": round(disk.free / (1024 ** 3), 2),
                "history": self._disk_history[-max_len:],
            },
            "network": {
                "send_rate_kbps": round(net_send_rate / 1024, 1),
                "recv_rate_kbps": round(net_recv_rate / 1024, 1),
                "total_sent_mb": round(net.bytes_sent / (1024 ** 2), 1),
                "total_recv_mb": round(net.bytes_recv / (1024 ** 2), 1),
            },
            "battery": battery_info,
        }

    def get_top_processes(self) -> List[Dict]:
        """Return top N processes by CPU usage."""
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
            try:
                info = p.info
                if info["cpu_percent"] is not None and info["name"]:
                    procs.append({
                        "pid": info["pid"],
                        "name": info["name"],
                        "cpu": round(info["cpu_percent"], 1),
                        "memory": round(info["memory_percent"] or 0, 1),
                        "status": info["status"],
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        procs.sort(key=lambda x: x["cpu"], reverse=True)
        self._top_processes = procs[: monitoring.PROCESS_TOP_N]
        return self._top_processes

    def detect_applications(self) -> Dict[str, List[str]]:
        """Detect known application categories currently running."""
        running = {p.info["name"].lower() for p in
                   psutil.process_iter(["name"]) if p.info.get("name")}

        detected: Dict[str, List[str]] = {}
        for category, patterns in {
            "gaming": app_patterns.GAMING,
            "video_editing": app_patterns.VIDEO_EDITING,
            "3d_rendering": app_patterns.RENDERING_3D,
            "streaming": app_patterns.STREAMING,
            "development": app_patterns.DEVELOPMENT,
            "browsers": app_patterns.BROWSERS,
        }.items():
            matches = [p for p in patterns if p.lower() in running]
            if matches:
                detected[category] = matches

        self._detected_apps = detected
        return detected

    def get_health_score(self) -> int:
        """Compute an overall system health score (0-100)."""
        try:
            cpu = psutil.cpu_percent(interval=0)
            mem = psutil.virtual_memory().percent
            disk = psutil.disk_usage("C:\\" if psutil.WINDOWS else "/").percent

            # Lower usage = higher health
            cpu_score = max(0, 100 - cpu)
            mem_score = max(0, 100 - mem)
            disk_score = max(0, 100 - disk)

            # Weighted average
            score = int(cpu_score * 0.4 + mem_score * 0.35 + disk_score * 0.25)
            return min(100, max(0, score))
        except Exception:
            return 50

    # ── Private ──────────────────────────────────────────────────────────

    @staticmethod
    def _get_battery() -> Dict:
        """Get battery information if available."""
        try:
            bat = psutil.sensors_battery()
            if bat:
                time_left = None
                if bat.secsleft and bat.secsleft != psutil.POWER_TIME_UNLIMITED and bat.secsleft > 0:
                    time_left = bat.secsleft
                return {
                    "present": True,
                    "percent": bat.percent,
                    "plugged": bat.power_plugged,
                    "time_left_sec": time_left,
                    "power_source": "AC" if bat.power_plugged else "Battery",
                }
        except Exception:
            pass
        return {
            "present": False,
            "percent": 100,
            "plugged": True,
            "time_left_sec": None,
            "power_source": "AC",
        }
