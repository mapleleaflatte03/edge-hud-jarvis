"""Test Depth-Anything v2."""
import pytest
import numpy as np
from pathlib import Path


def test_depth_import():
    """Test Depth-Anything module import."""
    from src.cv.depth_anything import DepthAnythingV2
    assert DepthAnythingV2 is not None


@pytest.mark.skipif(
    not Path("models/depth_anything_v2_small.onnx").exists(),
    reason="Depth model not found"
)
def test_depth_load_model():
    """Test loading Depth-Anything model."""
    from src.cv.depth_anything import DepthAnythingV2
    
    estimator = DepthAnythingV2(model_path="models/depth_anything_v2_small.onnx")
    
    assert estimator is not None
    assert estimator.session is not None


@pytest.mark.skipif(
    not Path("models/depth_anything_v2_small.onnx").exists(),
    reason="Depth model not found"
)
def test_depth_forward():
    """Test depth estimation with dummy input."""
    from src.cv.depth_anything import DepthAnythingV2
    
    estimator = DepthAnythingV2(model_path="models/depth_anything_v2_small.onnx")
    
    # Create dummy image
    dummy_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    # Estimate depth
    depth_map = estimator.estimate(dummy_image)
    
    # Verify output
    assert isinstance(depth_map, np.ndarray)
    assert depth_map.shape == (480, 640)
    assert depth_map.min() >= 0.0
    assert depth_map.max() <= 1.0
