"""Test ByteTrack tracker."""
import pytest
import numpy as np


def test_bytetrack_import():
    """Test ByteTrack import."""
    from src.cv.bytetrack import ByteTracker
    assert ByteTracker is not None


def test_bytetrack_initialization():
    """Test ByteTrack initialization."""
    from src.cv.bytetrack import ByteTracker
    
    tracker = ByteTracker(
        track_thresh=0.5,
        match_thresh=0.8,
        track_buffer=30,
    )
    
    assert tracker is not None
    assert tracker.track_thresh == 0.5
    assert tracker.match_thresh == 0.8


def test_bytetrack_update():
    """Test ByteTrack update."""
    from src.cv.bytetrack import ByteTracker
    
    tracker = ByteTracker()
    
    # Frame 1: Two detections
    boxes = np.array([[10, 10, 50, 50], [100, 100, 150, 150]])
    scores = np.array([0.9, 0.85])
    class_ids = np.array([0, 1])
    
    tracks = tracker.update(boxes, scores, class_ids)
    
    # Should create 2 new tracks
    assert len(tracks) == 2
    
    # Frame 2: Same detections (should match)
    tracks = tracker.update(boxes, scores, class_ids)
    
    # Should maintain same tracks
    assert len(tracks) == 2


def test_bytetrack_empty_detections():
    """Test ByteTrack with no detections."""
    from src.cv.bytetrack import ByteTracker
    
    tracker = ByteTracker()
    
    # Empty detections
    boxes = np.array([])
    scores = np.array([])
    class_ids = np.array([])
    
    tracks = tracker.update(boxes, scores, class_ids)
    
    # Should return empty
    assert len(tracks) == 0
