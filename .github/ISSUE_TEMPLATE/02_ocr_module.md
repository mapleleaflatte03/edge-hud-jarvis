name: Feature - Add OCR Module
about: Integrate PP-OCRv4 or VietOCR for text detection and recognition
title: "[FEATURE] OCR Module Integration"
labels: enhancement, ocr, module
assignees: ''

---

## Description

Add Optical Character Recognition (OCR) module to detect and recognize text in video frames, with support for Vietnamese (VietOCR) or multi-language (PP-OCRv4).

## Requirements

### OCR Engine Options

**Option 1: PP-OCRv4** (PaddlePaddle)
- Pros: Multi-language, ONNX exportable, good performance
- Cons: Larger model size

**Option 2: VietOCR** (Vietnamese-specific)
- Pros: Optimized for Vietnamese, smaller model
- Cons: Limited to Vietnamese

### Functionality

- Text detection (bounding boxes)
- Text recognition (extracted text)
- Confidence scores
- Optional: Language detection

## Implementation Plan

1. **Create `src/cv/ocr.py`**
   - `OCRDetector` class with ONNX backend
   - Detection + recognition pipeline
   - DirectML support

2. **Export Script**
   - `scripts/export_ocr.py` for model conversion
   - FP16 optimization

3. **Config Updates**
   ```yaml
   ocr:
     enabled: false
     model: "pp-ocrv4"  # or "vietocr"
     detection_model_path: "models/ocr_det.onnx"
     recognition_model_path: "models/ocr_rec.onnx"
     lang: "vi"
   ```

4. **Integration**
   - Add to `scripts/infer_yolo11_directml.py` (optional mode)
   - Render text boxes on HUD

## Acceptance Criteria

- [ ] OCR module loads without errors
- [ ] Text detection works on sample images
- [ ] Recognition accuracy >85% on Vietnamese text
- [ ] FPS impact <5 (when enabled)
- [ ] Config toggle for OCR on/off
- [ ] Tests for OCR module
- [ ] README updated

## Files to Create/Modify

- `src/cv/ocr.py` (new)
- `scripts/export_ocr.py` (new)
- `scripts/infer_yolo11_directml.py` (add OCR option)
- `config.example.yaml` (add OCR section)
- `requirements.txt` (add paddleocr or vietocr)
- `tests/test_ocr.py` (new)

## Resources

- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- [VietOCR](https://github.com/pbcquoc/vietocr)
- [ONNX Model Zoo - OCR](https://github.com/onnx/models)

## Difficulty

⭐⭐⭐ Medium - Requires ONNX export and pipeline integration.
