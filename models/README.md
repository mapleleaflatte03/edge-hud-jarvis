# Models Directory

This directory should contain ONNX model files.

## Required Models

### 1. YOLO11n FP16

**File:** `yolo11n_fp16.onnx`

**Export:**
```powershell
python scripts/export_yolo11.py
```

**Size:** ~6 MB

### 2. Depth-Anything v2 Small

**File:** `depth_anything_v2_small.onnx`

**Download:** See [Depth-Anything-V2 GitHub](https://github.com/DepthAnything/Depth-Anything-V2) for ONNX export instructions.

**Size:** ~48 MB

## Optional Models

### OCR (PP-OCRv4 or VietOCR)

- `ocr_det.onnx` - Text detection
- `ocr_rec.onnx` - Text recognition

Export with:
```powershell
python scripts/export_ocr.py
```

## Notes

- Models are gitignored due to size
- Download or export before running inference
- Use `scripts/download_models.py` for guidance
