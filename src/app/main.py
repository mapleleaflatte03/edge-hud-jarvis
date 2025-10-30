"""Main HUD application with PySide6 transparent overlay."""
import sys
import cv2
import numpy as np
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from PySide6.QtGui import QImage, QPixmap, QPainter, QPen, QColor

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.cv.yolo11 import YOLO11Detector
from src.cv.bytetrack import ByteTracker
from src.io.camera import Camera
from src.core.config import load_config
from src.core.logger import setup_logger
from src.core.metrics import MetricsCollector


class CameraThread(QThread):
    """Thread for camera capture and inference."""
    
    frame_ready = Signal(np.ndarray, list, dict)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.running = False
        self.paused = False
        
    def run(self):
        """Main camera loop."""
        # Initialize camera
        camera = Camera(
            camera_index=self.config.camera.index,
            width=self.config.camera.width,
            height=self.config.camera.height,
            fps=self.config.camera.fps,
            backend=self.config.camera.backend,
        )
        
        # Check model exists
        model_path = Path(self.config.yolo.model_path)
        if not model_path.exists():
            print(f"Model not found: {model_path}")
            print("Please run: python scripts/export_yolo11.py")
            return
        
        # Initialize detector
        detector = YOLO11Detector(
            model_path=str(model_path),
            conf_threshold=self.config.yolo.conf_threshold,
            iou_threshold=self.config.yolo.iou_threshold,
        )
        
        # Initialize tracker
        tracker = ByteTracker(
            track_thresh=self.config.tracker.track_thresh,
            match_thresh=self.config.tracker.match_thresh,
            track_buffer=self.config.tracker.track_buffer,
        )
        
        # Metrics
        metrics = MetricsCollector()
        
        self.running = True
        
        try:
            while self.running:
                if self.paused:
                    self.msleep(100)
                    continue
                
                ret, frame = camera.read()
                if not ret:
                    continue
                
                # Detect
                boxes, scores, class_ids = detector.detect(frame)
                
                # Filter by class
                if self.config.yolo.classes_keep:
                    keep_mask = np.array([
                        detector.get_class_name(cid) in self.config.yolo.classes_keep
                        for cid in class_ids
                    ])
                    boxes = boxes[keep_mask]
                    scores = scores[keep_mask]
                    class_ids = class_ids[keep_mask]
                
                # Track
                tracks = tracker.update(boxes, scores, class_ids)
                
                # Metrics
                metrics.record_frame()
                
                # Emit frame with detections
                metrics_data = {
                    "fps": metrics.get_fps(),
                    "num_objects": len(tracks),
                }
                
                self.frame_ready.emit(frame, tracks, metrics_data)
                
        finally:
            camera.release()
    
    def stop(self):
        """Stop camera thread."""
        self.running = False
        self.wait()


class HUDWindow(QMainWindow):
    """Transparent HUD overlay window."""
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.current_frame = None
        self.current_tracks = []
        self.current_metrics = {}
        
        self.init_ui()
        
    def init_ui(self):
        """Initialize UI."""
        # Window properties
        self.setWindowTitle("Edge HUD Jarvis")
        self.setGeometry(100, 100, 1280, 720)
        
        # Transparent window
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        
        # Click-through (optional, can be toggled)
        if self.config.hud.click_through:
            self.setAttribute(Qt.WA_TransparentForMouseEvents)
        
        # Label for display
        self.label = QLabel(self)
        self.label.setGeometry(0, 0, 1280, 720)
        
    def update_frame(self, frame, tracks, metrics):
        """Update HUD with new frame."""
        self.current_frame = frame
        self.current_tracks = tracks
        self.current_metrics = metrics
        
        # Draw on frame
        vis_frame = self.draw_overlays(frame.copy(), tracks, metrics)
        
        # Convert to QImage
        h, w, ch = vis_frame.shape
        bytes_per_line = ch * w
        q_image = QImage(vis_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        q_image = q_image.rgbSwapped()
        
        # Display
        pixmap = QPixmap.fromImage(q_image)
        self.label.setPixmap(pixmap)
        
    def draw_overlays(self, frame, tracks, metrics):
        """Draw HUD overlays."""
        # Draw tracks
        for track in tracks:
            bbox = track["bbox"].astype(int)
            x1, y1, x2, y2 = bbox
            track_id = track["track_id"]
            
            # Draw box
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
            
            # Draw ID
            label = f"ID: {track_id}"
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
        
        # Draw ROI if enabled
        if self.config.roi.enabled:
            for region in self.config.roi.regions:
                polygon = np.array(region.polygon, dtype=np.int32)
                cv2.polylines(frame, [polygon], True, (0, 255, 255), 2)
        
        # Draw metrics
        fps = metrics.get("fps", 0)
        num_objects = metrics.get("num_objects", 0)
        
        # Semi-transparent overlay
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (300, 100), (0, 0, 0), -1)
        frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
        
        cv2.putText(frame, f"FPS: {fps:.1f}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Objects: {num_objects}", (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return frame
    
    def keyPressEvent(self, event):
        """Handle keyboard events."""
        if event.key() == Qt.Key_Q or event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() == Qt.Key_F8:
            # Toggle visibility
            self.setVisible(not self.isVisible())


def main():
    """Main entry point."""
    print("=" * 60)
    print("Edge HUD Jarvis - Transparent HUD Overlay")
    print("=" * 60)
    print("\nNote: Full HUD implementation requires model files.")
    print("This is a minimal stub for demonstration.")
    print("\nTo run inference instead:")
    print("  python scripts/infer_yolo11_directml.py")
    print("=" * 60)
    
    # Load config
    config = load_config("config.example.yaml")
    logger = setup_logger(log_dir=config.logging.log_dir, level=config.logging.level)
    
    # Create Qt application
    app = QApplication(sys.argv)
    
    # Create HUD window
    window = HUDWindow(config)
    
    # Create camera thread
    camera_thread = CameraThread(config)
    camera_thread.frame_ready.connect(window.update_frame)
    
    # Start camera
    camera_thread.start()
    
    # Show window
    window.show()
    
    print("\nHUD window opened.")
    print("Press 'Q' or 'ESC' to quit.")
    print("Press 'F8' to toggle visibility.\n")
    
    # Run app
    try:
        sys.exit(app.exec())
    finally:
        camera_thread.stop()
        logger.info("HUD application stopped")


if __name__ == "__main__":
    main()
