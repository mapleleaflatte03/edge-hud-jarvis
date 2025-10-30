# Edge HUD Jarvis Documentation

Welcome to Edge HUD Jarvis - a real-time computer vision HUD optimized for AMD Ryzen iGPUs using DirectML.

## Quick Links

- [Architecture](architecture.md) - System design and pipeline
- [Benchmarks](benchmarks.md) - Performance metrics
- [GitHub Repository](https://github.com/<your-username>/edge-hud-jarvis)

## Overview

Edge HUD Jarvis demonstrates modern computer vision capabilities running locally on Windows laptops without CUDA:

- **YOLO11n** object detection with FP16 precision
- **ByteTrack** multi-object tracking
- **Depth-Anything v2** monocular depth estimation
- **Transparent HUD** overlay with real-time metrics

## Getting Started

### Prerequisites

- Windows 10/11
- Python 3.11+
- AMD Ryzen iGPU (or any DirectML-compatible GPU)

### Installation

```powershell
# Clone repository
git clone https://github.com/<your-username>/edge-hud-jarvis.git
cd edge-hud-jarvis

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Export YOLO11 model
python scripts/export_yolo11.py
```

### Run Inference

```powershell
# YOLO11 detection
python scripts/infer_yolo11_directml.py

# Depth estimation
python scripts/infer_depth_anything_v2.py

# Full benchmark
python scripts/bench.py
```

## Features

### Object Detection & Tracking

- YOLOv11n with FP16 optimization
- ByteTrack for robust tracking
- Configurable confidence and IoU thresholds
- Class filtering via YAML config

### Depth Estimation

- Depth-Anything v2 small model
- Colormap visualization (inferno, viridis, jet)
- Blending with original image
- Real-time processing

### HUD Overlay

- Transparent, click-through window
- FPS and latency display
- Object count and tracking IDs
- ROI polygon overlay
- Keyboard shortcuts (F8 to toggle)

## Configuration

Edit `config.example.yaml` to customize:

- Camera settings (resolution, FPS, backend)
- Detection thresholds
- Tracking parameters
- ROI regions
- HUD display options

## Performance

Target: **>10 FPS @ 720p on AMD Ryzen iGPU**

See [Benchmarks](benchmarks.md) for detailed results.

## Contributing

See [README.md](https://github.com/<your-username>/edge-hud-jarvis) for contribution guidelines.

## License

MIT License - See LICENSE for details.
