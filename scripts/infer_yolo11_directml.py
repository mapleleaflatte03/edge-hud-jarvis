"""Inference script for YOLO11 with DirectML on webcam."""
import sys
import cv2
import numpy as np
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cv.yolo11 import YOLO11Detector
from src.cv.bytetrack import ByteTracker
from src.io.camera import Camera
from src.core.config import load_config
from src.core.logger import setup_logger
from src.core.metrics import MetricsCollector


def draw_detections(
    frame: np.ndarray,
    boxes: np.ndarray,
    scores: np.ndarray,
    class_ids: np.ndarray,
    detector: YOLO11Detector
) -> np.ndarray:
    """Draw bounding boxes on frame."""
    for box, score, class_id in zip(boxes, scores, class_ids):
        x1, y1, x2, y2 = box.astype(int)
        
        # Draw box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # Draw label
        label = f"{detector.get_class_name(class_id)}: {score:.2f}"
        (label_w, label_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(frame, (x1, y1 - label_h - 10), (x1 + label_w, y1), (0, 255, 0), -1)
        cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    return frame


def draw_tracks(frame: np.ndarray, tracks: list) -> np.ndarray:
    """Draw tracked objects."""
    for track in tracks:
        track_id = track["track_id"]
        bbox = track["bbox"].astype(int)
        
        x1, y1, x2, y2 = bbox
        
        # Draw box with different color for tracks
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
        
        # Draw track ID
        label = f"ID: {track_id}"
        cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
    
    return frame


def draw_roi(frame: np.ndarray, roi_regions: list) -> np.ndarray:
    """Draw ROI polygons."""
    for region in roi_regions:
        polygon = np.array(region.polygon, dtype=np.int32)
        cv2.polylines(frame, [polygon], True, (0, 255, 255), 2)
        
        # Draw region name
        center = polygon.mean(axis=0).astype(int)
        cv2.putText(frame, region.name, tuple(center), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    
    return frame


def draw_metrics(frame: np.ndarray, fps: float, num_objects: int, latency_ms: float) -> np.ndarray:
    """Draw FPS and metrics on frame."""
    h, w = frame.shape[:2]
    
    # Semi-transparent overlay
    overlay = frame.copy()
    cv2.rectangle(overlay, (10, 10), (300, 120), (0, 0, 0), -1)
    frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
    
    # Draw text
    y_offset = 35
    cv2.putText(frame, f"FPS: {fps:.1f}", (20, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    y_offset += 30
    cv2.putText(frame, f"Objects: {num_objects}", (20, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    y_offset += 30
    cv2.putText(frame, f"Latency: {latency_ms:.1f}ms", (20, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    return frame


def main():
    """Main inference loop."""
    # Load config
    config = load_config("config.example.yaml")
    logger = setup_logger(log_dir=config.logging.log_dir, level=config.logging.level)
    
    logger.info("Starting YOLO11 DirectML inference")
    
    # Check if model exists
    model_path = Path(config.yolo.model_path)
    if not model_path.exists():
        logger.error(f"Model not found: {model_path}")
        print(f"\n❌ Model not found: {model_path}")
        print(f"\nPlease export the model first:")
        print(f"  python scripts/export_yolo11.py")
        return
    
    # Initialize detector
    print(f"\nLoading YOLO11 detector from {model_path}...")
    detector = YOLO11Detector(
        model_path=str(model_path),
        conf_threshold=config.yolo.conf_threshold,
        iou_threshold=config.yolo.iou_threshold,
    )
    
    # Initialize tracker
    tracker = ByteTracker(
        track_thresh=config.tracker.track_thresh,
        match_thresh=config.tracker.match_thresh,
        track_buffer=config.tracker.track_buffer,
        frame_rate=config.tracker.frame_rate,
    )
    
    # Initialize camera
    print(f"Opening camera {config.camera.index}...")
    camera = Camera(
        camera_index=config.camera.index,
        width=config.camera.width,
        height=config.camera.height,
        fps=config.camera.fps,
        backend=config.camera.backend,
    )
    
    if not camera.is_opened:
        logger.error("Failed to open camera")
        print("❌ Failed to open camera")
        return
    
    # Initialize metrics
    metrics = MetricsCollector()
    
    print("\n" + "=" * 60)
    print("Press 'q' to quit, 's' to save screenshot")
    print("=" * 60 + "\n")
    
    try:
        while True:
            # Read frame
            ret, frame = camera.read()
            if not ret:
                logger.warning("Failed to read frame")
                continue
            
            # Measure inference time
            start_time = time.perf_counter()
            
            # Detect objects
            boxes, scores, class_ids = detector.detect(frame)
            
            # Filter by class if configured
            if config.yolo.classes_keep:
                keep_mask = np.array([
                    detector.get_class_name(cid) in config.yolo.classes_keep
                    for cid in class_ids
                ])
                boxes = boxes[keep_mask]
                scores = scores[keep_mask]
                class_ids = class_ids[keep_mask]
            
            # Track objects
            tracks = tracker.update(boxes, scores, class_ids)
            
            # Measure latency
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            
            # Update metrics
            metrics.record_frame(latency_ms)
            
            # Draw visualizations
            vis_frame = frame.copy()
            
            # Draw ROI if enabled
            if config.roi.enabled and config.roi.regions:
                vis_frame = draw_roi(vis_frame, config.roi.regions)
            
            # Draw detections or tracks
            if len(tracks) > 0:
                vis_frame = draw_tracks(vis_frame, tracks)
            else:
                vis_frame = draw_detections(vis_frame, boxes, scores, class_ids, detector)
            
            # Draw metrics
            fps = metrics.get_fps()
            vis_frame = draw_metrics(vis_frame, fps, len(tracks), latency_ms)
            
            # Show frame
            cv2.imshow("YOLO11 DirectML Inference", vis_frame)
            
            # Handle keyboard
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                screenshot_path = f"screenshot_{int(time.time())}.jpg"
                cv2.imwrite(screenshot_path, vis_frame)
                print(f"Screenshot saved: {screenshot_path}")
            
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        # Cleanup
        camera.release()
        cv2.destroyAllWindows()
        
        # Print final metrics
        summary = metrics.get_summary()
        print("\n" + "=" * 60)
        print("Final Metrics")
        print("=" * 60)
        print(f"  Total frames: {summary['frame_count']}")
        print(f"  Average FPS: {summary['fps']:.2f}")
        print(f"  Latency (mean): {summary['latency']['mean']:.2f} ms")
        print(f"  Latency (p50): {summary['latency']['p50']:.2f} ms")
        print(f"  Latency (p95): {summary['latency']['p95']:.2f} ms")
        print("=" * 60)
        
        logger.info("Inference stopped", extra={
            "fps": summary['fps'],
            "latency_ms": summary['latency']['mean'],
        })


if __name__ == "__main__":
    main()
