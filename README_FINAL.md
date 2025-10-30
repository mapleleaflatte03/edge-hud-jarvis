# 🎯 Edge HUD JARVIS - Production Ready

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![ONNX Runtime](https://img.shields.io/badge/ONNX-DirectML-green.svg)](https://onnxruntime.ai/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)](tests/)

**Real-time object detection & tracking with transparent HUD overlay, running locally on AMD Ryzen iGPU via DirectML.**

## ✨ Features

### 🚀 Core AI
- **YOLO11n Detection** - FP16 optimized ONNX model (5.16 MB)
- **ByteTrack Tracking** - Smooth multi-object tracking
- **DirectML Acceleration** - AMD/Intel GPU support
- **35+ FPS** - Real-time performance on laptop iGPU

### 🎨 Production HUD
- **Transparent Overlay** - Borderless, always-on-top window
- **Live Metrics** - FPS, latency, detections, tracks
- **System Monitor** - CPU/RAM/GPU usage in real-time
- **Keyboard Controls** - Pause, screenshot, record clips

### 🎤 Voice Control (Vietnamese)
- **Faster-Whisper** - Local speech recognition
- **Commands**:
  - `"bật phát hiện"` - Enable detection
  - `"tắt phát hiện"` - Disable detection
  - `"chụp ảnh"` - Take screenshot
  - `"lưu clip"` - Save 10-second clip
  - `"tạm dừng"` / `"tiếp tục"` - Pause/Resume
  - `"thoát"` - Quit

### 🛠️ Advanced Tools
- **ROI Editor** - Interactive polygon drawing
- **Evidence Pack** - Auto-generate benchmarks + screenshots
- **CI/CD** - GitHub Actions with pytest

## 🏃 Quick Start

### Prerequisites
- Windows 10/11
- Python 3.11+
- AMD Ryzen iGPU (or Intel/NVIDIA GPU with DirectML)

### Installation

```powershell
# Clone repo
git clone https://github.com/YOUR_USERNAME/edge-hud-jarvis.git
cd edge-hud-jarvis

# Create venv
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download model (if not included)
.\venv\Scripts\python.exe scripts/download_model.py
```

### Run Production HUD

```powershell
.\venv\Scripts\python.exe hud_final.py
```

**Controls:**
- `Q` / `ESC` - Quit
- `SPACE` - Pause/Resume
- `H` - Help overlay
- `S` - Screenshot
- `R` - Record 10s clip
- `V` - Toggle voice control
- `F` - Fullscreen

## 📊 Performance

Tested on **AMD Ryzen 7 5700U** (integrated graphics):

| Model | Size | FPS | Latency (avg) | Latency (p95) |
|-------|------|-----|---------------|---------------|
| **yolo11n_fp16_true.onnx** | 5.16 MB | **35.92** | 27.82 ms | 29.14 ms |
| yolo11n_fp16.onnx | 10.21 MB | 28.42 | 35.19 ms | 36.78 ms |

**26% speedup** with true FP16 optimization!

## 🎨 Features Showcase

### 1. Transparent HUD Overlay
```powershell
.\venv\Scripts\python.exe hud_final.py
```
- Real-time bounding boxes with track IDs
- Live FPS/latency display
- CPU/RAM/GPU metrics
- ROI zones (if configured)

### 2. Voice Control (Vietnamese)
Press `V` in HUD to enable:
```
"bật phát hiện"   → ✅ Enable
"tắt phát hiện"   → ❌ Disable
"chụp ảnh"        → 📸 Screenshot
"lưu clip"        → 🎥 Save 10s
```

### 3. ROI Polygon Editor
```powershell
.\venv\Scripts\python.exe scripts/roi_editor.py
```
- Click to draw polygon
- Right-click to close
- `S` to save to config.yaml

### 4. Evidence Pack Generation
```powershell
.\venv\Scripts\python.exe scripts/generate_evidence.py
```
Generates `evidence.zip` with:
- System info JSON
- Benchmark results
- Demo screenshots
- SHA256 model hashes

## 📁 Project Structure

```
edge-hud-jarvis/
├── hud_final.py              # 🎯 Main production HUD
├── src/
│   ├── cv/
│   │   ├── yolo11.py         # YOLO11 detector
│   │   └── bytetrack.py      # ByteTrack tracker
│   ├── voice/
│   │   └── voice_control.py  # Faster-Whisper integration
│   └── core/
│       ├── config.py         # YAML config loader
│       ├── logger.py         # Logging setup
│       └── metrics.py        # FPS/latency tracking
├── scripts/
│   ├── roi_editor.py         # Interactive ROI tool
│   ├── generate_evidence.py # Evidence pack generator
│   └── convert_fp16.py       # FP16 optimizer
├── models/
│   └── yolo11n_fp16_true.onnx # Optimized model (5.16 MB)
├── config.example.yaml       # Configuration template
└── tests/                    # Unit tests (pytest)
```

## ⚙️ Configuration

Edit `config.example.yaml`:

```yaml
camera:
  index: 0        # Camera ID
  width: 1280
  height: 720

yolo:
  model_path: models/yolo11n_fp16_true.onnx
  conf_threshold: 0.3
  iou_threshold: 0.5
  input_size: [640, 640]

tracker:
  track_thresh: 0.5
  match_thresh: 0.8
  track_buffer: 30

roi:
  enabled: true
  regions:
    - name: zone_1
      polygon:
        - [100, 100]
        - [500, 100]
        - [500, 400]
        - [100, 400]
```

## 🧪 Testing

```powershell
# Run unit tests
.\venv\Scripts\python.exe -m pytest tests/ -v

# Benchmark
.\venv\Scripts\python.exe benchmark_multi.py

# Test webcam
.\venv\Scripts\python.exe test_webcam.py
```

## 📦 Evidence Pack

Auto-generate proof of performance:

```powershell
.\venv\Scripts\python.exe scripts/generate_evidence.py
```

Creates `evidence.zip` containing:
- `system_info.json` - CPU/GPU/RAM specs
- `benchmark_results.json` - FPS/latency stats
- `screenshots/` - Demo captures
- `README.md` - Formatted report

Upload to GitHub releases for transparency!

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📝 License

MIT License - see [LICENSE](LICENSE)

## 🙏 Acknowledgments

- [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics) - Detection model
- [ByteTrack](https://github.com/ifzhang/ByteTrack) - Tracking algorithm
- [ONNX Runtime](https://onnxruntime.ai/) - DirectML acceleration
- [Faster-Whisper](https://github.com/guillaumekln/faster-whisper) - Voice recognition
- [PySide6](https://www.qt.io/qt-for-python) - GUI framework

## 📞 Support

- Issues: [GitHub Issues](https://github.com/YOUR_USERNAME/edge-hud-jarvis/issues)
- Discussions: [GitHub Discussions](https://github.com/YOUR_USERNAME/edge-hud-jarvis/discussions)

---

**Made with ❤️ for edge AI enthusiasts**
