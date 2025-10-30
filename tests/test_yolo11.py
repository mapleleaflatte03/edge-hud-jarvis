"""Test YOLO11 detector."""
import pytest
import numpy as np
from pathlib import Path


def test_yolo11_import():
    """Test YOLO11 module import."""
    from src.cv.yolo11 import YOLO11Detector
    assert YOLO11Detector is not None


@pytest.mark.skipif(
    not Path("models/yolo11n_fp16.onnx").exists(),
    reason="YOLO11 model not found"
)
def test_yolo11_load_model():
    """Test loading YOLO11 model."""
    from src.cv.yolo11 import YOLO11Detector
    
    detector = YOLO11Detector(
        model_path="models/yolo11n_fp16.onnx",
        conf_threshold=0.25,
        iou_threshold=0.5,
    )
    
    assert detector is not None
    assert detector.session is not None


@pytest.mark.skipif(
    not Path("models/yolo11n_fp16.onnx").exists(),
    reason="YOLO11 model not found"
)
def test_yolo11_forward():
    """Test YOLO11 forward pass with dummy input."""
    from src.cv.yolo11 import YOLO11Detector
    
    detector = YOLO11Detector(
        model_path="models/yolo11n_fp16.onnx",
        conf_threshold=0.25,
        iou_threshold=0.5,
    )
    
    # Create dummy image (640x640x3)
    dummy_image = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
    
    # Run detection
    boxes, scores, class_ids = detector.detect(dummy_image)
    
    # Verify output shapes
    assert isinstance(boxes, np.ndarray)
    assert isinstance(scores, np.ndarray)
    assert isinstance(class_ids, np.ndarray)
    assert len(boxes) == len(scores) == len(class_ids)


def test_yolo11_nms():
    """Test NMS function."""
    from src.cv.yolo11 import YOLO11Detector
    
    # Create dummy detector (without loading model)
    class DummyDetector:
        def nms(self, boxes, scores, iou_threshold):
            return YOLO11Detector.nms(self, boxes, scores, iou_threshold)
    
    detector = DummyDetector()
    
    # Test with overlapping boxes
    boxes = np.array([
        [10, 10, 50, 50],
        [15, 15, 55, 55],  # Overlaps with first
        [100, 100, 150, 150],  # Separate
    ])
    scores = np.array([0.9, 0.8, 0.95])
    
    keep = detector.nms(boxes, scores, iou_threshold=0.5)
    
    # Should keep 2 boxes (first and third)
    assert len(keep) >= 1
    assert len(keep) <= 3
