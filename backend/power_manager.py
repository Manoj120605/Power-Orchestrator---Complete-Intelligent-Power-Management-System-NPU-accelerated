"""
Power Manager Module
Windows power scheme control via powercfg
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional

from backend.config import power
from backend.utils import run_shell

logger = logging.getLogger(__name__)


class PowerManager:
    """Controls Windows power schemes and tracks power profile changes."""

    def __init__(self):
        self._active_profile: str = "BALANCED"
        self._profile_history: List[Dict] = []
        self._last_change: Optional[datetime] = None

    def get_status(self) -> Dict:
        """Return current power management status."""
        current = self._detect_active_scheme()
        profile_config = power.PROFILES.get(self._active_profile, power.PROFILES["BALANCED"])

        return {
            "active_profile": self._active_profile,
            "profile_label": profile_config["label"],
            "profile_color": profile_config["color"],
            "detected_scheme": current,
            "last_change": self._last_change.isoformat() if self._last_change else None,
            "available_profiles": {
                k: {"label": v["label"], "color": v["color"], "cpu_max": v["cpu_max_percent"]}
                for k, v in power.PROFILES.items()
            },
            "history": self._profile_history[-10:],
        }

    def set_profile(self, profile_name: str) -> Dict:
        """Switch to the specified power profile."""
        profile_name = profile_name.upper()
        if profile_name not in power.PROFILES:
            return {"ok": False, "error": f"Unknown profile: {profile_name}"}

        profile = power.PROFILES[profile_name]
        guid = profile["scheme_guid"]

        # Execute powercfg command
        result = run_shell(f"powercfg /setactive {guid}")

        if result["ok"]:
            old = self._active_profile
            self._active_profile = profile_name
            self._last_change = datetime.now()
            self._profile_history.append({
                "time": self._last_change.isoformat(),
                "from": old,
                "to": profile_name,
                "auto": False,
            })
            logger.info(f"Power profile switched: {old} -> {profile_name}")
            return {"ok": True, "profile": profile_name, "label": profile["label"]}
        else:
            logger.warning(f"Failed to set power profile: {result['stderr']}")
            return {"ok": False, "error": result["stderr"] or "powercfg failed (need admin?)"}

    def auto_switch(self, recommended: str, reason: str = "") -> Dict:
        """Automatic profile switch by the optimization engine."""
        recommended = recommended.upper()
        if recommended == self._active_profile:
            return {"ok": True, "profile": self._active_profile, "changed": False}

        result = self.set_profile(recommended)
        if result.get("ok"):
            # Mark as automatic
            if self._profile_history:
                self._profile_history[-1]["auto"] = True
                self._profile_history[-1]["reason"] = reason
            result["changed"] = True
        return result

    # ── Private ──────────────────────────────────────────────────────────

    def _detect_active_scheme(self) -> str:
        """Detect the currently active Windows power scheme."""
        result = run_shell("powercfg /getactivescheme")
        if result["ok"]:
            output = result["stdout"]
            # Parse GUID from output
            for name, cfg in power.PROFILES.items():
                if cfg["scheme_guid"].lower() in output.lower():
                    self._active_profile = name
                    return name
        return self._active_profile
