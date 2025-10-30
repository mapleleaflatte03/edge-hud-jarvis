# Data Directory

This directory contains test data and sample files.

## Contents

- `sample.jpg` - Sample image for testing
- Video files (gitignored)
- GIF exports (gitignored)

## Usage

```python
# Test with sample image
from src.cv.yolo11 import YOLO11Detector
import cv2

detector = YOLO11Detector("models/yolo11n_fp16.onnx")
image = cv2.imread("data/sample.jpg")
boxes, scores, class_ids = detector.detect(image)
```
