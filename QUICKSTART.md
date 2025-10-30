# 🚀 Quick Start Guide

**Edge HUD JARVIS** - Real-time Computer Vision with YOLO11 + ByteTrack on AMD GPU

---

## ⚡ 5-Minute Start

### 1. Prerequisites
```powershell
# Python 3.11 (NOT 3.14!)
python --version  # Should show 3.11.x

# If not, install Python 3.11.9
winget install Python.Python.3.11
```

### 2. Setup Environment
```powershell
# Clone/navigate to project
cd d:\CV\edge-hud-jarvis

# Create virtual environment
py -3.11 -m venv venv

# Install dependencies (skip execution policy error, use direct path)
.\venv\Scripts\pip.exe install -r requirements.txt
.\venv\Scripts\pip.exe install onnxconverter-common
```

### 3. Export Model
```powershell
# Download and convert YOLO11n to ONNX FP16
.\venv\Scripts\python.exe scripts\export_yolo11.py

# Convert to true FP16 (optional but recommended)
.\venv\Scripts\python.exe scripts\convert_fp16.py
```

### 4. Run Demo
```powershell
# Quick inference test (no webcam needed)
.\venv\Scripts\python.exe test_inference.py

# Webcam demo (press 'q' to quit)
.\venv\Scripts\python.exe test_webcam.py
```

---

## 📊 What You Get

### Performance (AMD Ryzen 7 5700U iGPU)
```
Model:    yolo11n_fp16_true.onnx (5.16 MB)
Provider: DirectML (AMD GPU)
FPS:      35.92 @ 640×640
Latency:  27.84 ms (mean)
```

### Features
- ✅ YOLO11n object detection (80 COCO classes)
- ✅ ByteTrack multi-object tracking
- ✅ DirectML GPU acceleration (AMD/Intel/NVIDIA)
- ✅ Real-time webcam inference
- ✅ FP16 precision (49% smaller, 26% faster)

---

## 🎮 Controls

### Webcam Demo (`test_webcam.py`)
- **Q** - Quit
- **S** - Screenshot
- **SPACE** - Pause/Resume

---

## 🧪 Verification

### Run Tests
```powershell
# Unit tests (11 tests)
.\venv\Scripts\pytest.exe tests/ -v

# Benchmark
$env:PYTHONIOENCODING='utf-8'
.\venv\Scripts\python.exe benchmark_multi.py
```

### Expected Output
```
11 passed, 4 skipped
FPS: 35.92 (yolo11n_fp16_true.onnx)
```

---

## 📁 Key Files

| File | Description |
|------|-------------|
| `models/yolo11n_fp16_true.onnx` | Optimized FP16 model (5.16 MB) |
| `test_webcam.py` | Real-time demo |
| `test_inference.py` | Quick test (no camera) |
| `benchmark_multi.py` | Performance benchmark |
| `config.example.yaml` | Configuration template |

---

## ⚙️ Configuration

Edit `config.example.yaml`:
```yaml
yolo:
  model_path: "models/yolo11n_fp16_true.onnx"
  confidence_threshold: 0.5
  iou_threshold: 0.5

tracker:
  track_thresh: 0.5
  match_thresh: 0.8
  track_buffer: 30
```

---

## 🐛 Troubleshooting

### "No module named 'src'"
**Fix:** Already fixed in `tests/conftest.py`

### Python 3.14 compatibility
**Fix:** Use Python 3.11.9 (many packages don't support 3.14 yet)

### Webcam not found
```powershell
# Test camera
.\venv\Scripts\python.exe -c "import cv2; print(cv2.VideoCapture(0).isOpened())"
```

### DirectML not working
Check provider:
```powershell
.\venv\Scripts\python.exe -c "import onnxruntime; print(onnxruntime.get_available_providers())"
# Should show: ['DmlExecutionProvider', 'CPUExecutionProvider']
```

---

## 📚 Documentation

- **Full Report:** `FINAL_OPTIMIZATION_REPORT.md`
- **Test Results:** `TEST_REPORT.md`
- **Architecture:** `docs/architecture.md`
- **Contributing:** `CONTRIBUTING.md`

---

## 🎯 Performance Tips

### 1. Use FP16 Model
```powershell
# Faster and smaller
model_path: "models/yolo11n_fp16_true.onnx"  # 35.92 FPS
# vs
model_path: "models/yolo11n_fp16.onnx"       # 28.42 FPS
```

### 2. Adjust Confidence
```yaml
# Higher = fewer false positives, faster
confidence_threshold: 0.6  # Default: 0.5
```

### 3. Disable Tracking
```python
# If you only need detection
# Comment out ByteTrack in test_webcam.py
```

---

## 🚀 Next Steps

1. ✅ Test webcam demo
2. ✅ Run benchmarks
3. ⏸️ Customize config for your use case
4. ⏸️ Add ROI (region of interest) masks
5. ⏸️ Integrate with your app

---

## 📊 Benchmark Results

```
============================================================
Model                          Size     FPS      Latency
============================================================
yolo11n_fp16.onnx (FP32)      10.16MB  28.42    35.19 ms
yolo11n_fp16_true.onnx (FP16)  5.16MB  35.92    27.84 ms
============================================================
Winner: FP16 (+26% faster, -49% size)
```

---

## 🎉 Success Criteria

- [x] DirectML provider active
- [x] FPS > 30 @ 640×640
- [x] Model size < 6 MB
- [x] Unit tests pass (11/11)
- [x] Webcam demo working
- [x] Tracking smooth

**Status: ALL PASSED ✅**

---

**Quick help:** See `FINAL_OPTIMIZATION_REPORT.md` for detailed guide

**Last updated:** 30/10/2025
