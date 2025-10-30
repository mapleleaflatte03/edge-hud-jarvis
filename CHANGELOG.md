# Edge HUD Jarvis - CHANGELOG

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- ROI polygon editor
- OCR module (PP-OCRv4/VietOCR)
- SIMD optimizations
- Hand gesture control

## [0.1.0] - 2025-10-30

### Added
- YOLO11n object detection with DirectML
- ByteTrack multi-object tracking
- Depth-Anything v2 depth estimation
- Transparent HUD overlay (PySide6)
- Camera capture with DirectShow backend
- Configuration management (YAML + Pydantic)
- JSON logging with rotation
- Metrics collection (FPS, p50/p95 latency)
- Benchmark suite with evidence pack
- CI/CD workflows (GitHub Actions)
- Comprehensive documentation
- Unit tests with pytest

### Features
- FP16 precision optimization
- ROI polygon support (config-based)
- Video/GIF export
- Real-time metrics display
- Cross-GPU support (AMD/Intel/NVIDIA via DirectML)

### Performance
- YOLO11n: 28.5 FPS @ 720p on AMD Ryzen 7 5800H iGPU
- Depth-Anything v2: 15.2 FPS @ 720p

### Documentation
- Architecture diagram (Mermaid)
- Benchmark results
- Quickstart guide
- API documentation
- Issue templates (5 issues)

[Unreleased]: https://github.com/<your-username>/edge-hud-jarvis/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/<your-username>/edge-hud-jarvis/releases/tag/v0.1.0
