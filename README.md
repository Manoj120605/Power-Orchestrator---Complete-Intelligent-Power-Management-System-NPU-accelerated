# ⚡ Power Orchestrator v2.0

**Intelligent Power Management System with NPU Acceleration**

A real-time Windows power management dashboard that monitors system resources, predicts load patterns using ML, and automatically optimizes power profiles. Features genuine Intel NPU integration via OpenVINO with CPU fallback.

![Dashboard](https://img.shields.io/badge/Dashboard-Live-00D4FF?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?style=for-the-badge&logo=fastapi)
![OpenVINO](https://img.shields.io/badge/OpenVINO-NPU-8B5CF6?style=for-the-badge)

---

## Features

### 🖥️ Real-Time Dashboard
- **System Overview** — CPU, RAM, Disk gauges with live history charts
- **NPU Intelligence** — Inference pipeline visualization, model accuracy, CPU vs NPU latency comparison
- **Power Management** — One-click power profile switching (Eco/Balanced/Performance/Gaming)
- **Thermal Monitor** — Temperature gauges, trend charts, cooling profile control
- **Process Monitor** — Top processes table with application detection
- **Predictive Analytics** — ML-based load predictions for 5/15/30/60 minutes ahead

### 🧠 Intelligent Optimization
- Automatic power profile switching based on detected applications (gaming, rendering, etc.)
- ML-powered load prediction using RandomForest models
- Continuous learning from real usage patterns
- Thermal-aware throttling with automatic cooling profile adjustment

### 🔬 Intel NPU Integration
- Real OpenVINO Runtime integration for NPU device detection
- ONNX model export and NPU compilation via `core.compile_model(model, "NPU")`
- Automatic CPU fallback if NPU is not available
- NPU vs CPU inference benchmarking
- Model caching for fast subsequent loads

---

## Quick Start

```bash
# Clone the repository
git clone https://github.com/Manoj120605/Power-Orchestrator---Complete-Intelligent-Power-Management-System-NPU-accelerated.git
cd Power-Orchestrator---Complete-Intelligent-Power-Management-System-NPU-accelerated

# One-click start
python start.py
```

The launcher will:
1. Check Python version (3.9+ required)
2. Install dependencies automatically
3. Start the server on `http://localhost:8080`
4. Open the dashboard in your browser

---

## Project Structure

```
Power-Orchestrator/
├── backend/
│   ├── main.py                    # FastAPI application entry point
│   ├── config.py                  # Pydantic-based configuration
│   ├── utils.py                   # Logging, admin checks, helpers
│   ├── process_monitor.py         # psutil-based system monitoring
│   ├── thermal_monitor.py         # Temperature monitoring (WMI/simulated)
│   ├── power_manager.py           # Windows power scheme control
│   ├── performance_optimizer.py   # Intelligent optimization coordinator
│   ├── npu/
│   │   ├── detector.py            # NPU hardware detection via OpenVINO
│   │   ├── model_manager.py       # ONNX model training & NPU compilation
│   │   └── inference.py           # End-to-end inference pipeline
│   └── api/
│       ├── routes.py              # REST API endpoints
│       └── websocket.py           # Real-time WebSocket data push
├── frontend/
│   ├── index.html                 # Dashboard HTML
│   ├── css/styles.css             # Dark glassmorphism theme
│   └── js/
│       ├── app.js                 # Main controller
│       ├── dashboard.js           # System overview gauges
│       ├── charts.js              # Canvas chart renderer
│       ├── npu-panel.js           # NPU visualization
│       ├── thermal-panel.js       # Thermal display
│       ├── power-panel.js         # Power profile selector
│       ├── process-panel.js       # Process table
│       ├── websocket.js           # WebSocket connection
│       └── icons.js               # SVG icon system
├── models/                        # ONNX models (generated at runtime)
├── start.py                       # One-click launcher
├── requirements.txt               # Python dependencies
└── .gitignore
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `GET /` | GET | Dashboard UI |
| `GET /api/metrics` | GET | System metrics (CPU, RAM, disk, network) |
| `GET /api/processes` | GET | Top processes + app detection |
| `GET /api/health` | GET | System health score |
| `GET /api/thermal` | GET | Temperature readings |
| `POST /api/thermal/cooling` | POST | Set cooling profile |
| `GET /api/power` | GET | Power profile status |
| `POST /api/power/profile` | POST | Switch power profile |
| `GET /api/npu/status` | GET | NPU & model status |
| `GET /api/npu/benchmark` | GET | NPU vs CPU benchmark |
| `GET /api/predictions` | GET | Load predictions |
| `POST /api/optimize` | POST | Trigger optimization cycle |
| `WS /ws` | WebSocket | Real-time data stream |

---

## Requirements

- **Python 3.9+**
- **Windows 10/11** (for power management features)
- **Optional**: Intel Core Ultra CPU with NPU (for hardware acceleration)
- **Optional**: OpenVINO Runtime 2024.0+ (for NPU compilation)

### Core Dependencies
- FastAPI + Uvicorn (web server)
- psutil (system monitoring)
- NumPy + scikit-learn (ML predictions)
- Pydantic (configuration)

### Optional Dependencies
- `openvino` — Intel NPU/CPU inference
- `skl2onnx` — ONNX model export
- `wmi` + `pywin32` — Windows temperature monitoring

---

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `PO_PORT` | `8080` | Server port |
| `PO_DEBUG` | `false` | Debug mode |
| `PO_LOG_LEVEL` | `INFO` | Logging level |

---

## License

[MIT License](LICENSE)
