"""
Power Orchestrator — One-Click Launcher
Checks dependencies, starts the server, and opens the dashboard
"""

import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = int(os.getenv("PO_PORT", "8080"))
DASHBOARD_URL = f"http://{HOST}:{PORT}"


def check_python():
    """Ensure Python 3.9+."""
    ver = sys.version_info
    if ver < (3, 9):
        print(f"❌ Python 3.9+ required (you have {ver.major}.{ver.minor})")
        sys.exit(1)
    print(f"✓ Python {ver.major}.{ver.minor}.{ver.micro}")


def install_deps():
    """Install requirements if missing."""
    req_file = BASE_DIR / "requirements.txt"
    if not req_file.exists():
        print("⚠ requirements.txt not found")
        return

    print("Installing dependencies...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(req_file), "-q"],
        check=True,
    )
    print("✓ Dependencies installed")


def check_deps():
    """Quick check for critical imports."""
    missing = []
    for mod in ["fastapi", "uvicorn", "psutil", "numpy", "pydantic"]:
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)

    if missing:
        print(f"⚠ Missing: {', '.join(missing)} — installing...")
        install_deps()


def start_server():
    """Launch the uvicorn server."""
    print(f"\n🚀 Starting Power Orchestrator on {DASHBOARD_URL}")
    print("   Press Ctrl+C to stop\n")

    # Open browser after short delay
    def open_browser():
        time.sleep(2)
        webbrowser.open(DASHBOARD_URL)

    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    # Start uvicorn
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=HOST,
        port=PORT,
        log_level="info",
        reload=False,
    )


def main():
    os.chdir(str(BASE_DIR))
    print("=" * 50)
    print("  Power Orchestrator v2.0 — Launcher")
    print("=" * 50)

    check_python()
    check_deps()
    start_server()


if __name__ == "__main__":
    main()
