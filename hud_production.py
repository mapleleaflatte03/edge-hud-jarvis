"""Production HUD application with all features."""
import sys
import cv2
import numpy as np
import psutil
import time
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QPoint
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QBrush

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.cv.yolo11 import YOLO11Detector
from src.cv.bytetrack import ByteTracker
from src.core.config import load_config
from src.core.logger import setup_logger
from src.core.metrics import MetricsCollector

# Try to import GPUtil for GPU metrics
try:
    import GPUtil
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False


class InferenceThread(QThread):
    """Thread for camera + inference."""
    
    frame_ready = Signal(np.ndarray, list, dict, dict)  # frame, tracks, metrics, system_stats
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.running = False
        self.paused = False
        self.detection_enabled = True
        self.logger = setup_logger()
        
    def run(self):
        """Main inference loop."""
        try:
            # Open camera
            cap = cv2.VideoCapture(self.config.camera.index)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.camera.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.camera.height)
            
            if not cap.isOpened():
                self.logger.error("Failed to open camera")
                return
            
            # Load detector
            model_path = Path(self.config.yolo.model_path)
            if not model_path.exists():
                # Try alternative paths
                alternatives = [
                    "models/yolo11n_fp16_true.onnx",
                    "models/yolo11n_fp16.onnx",
                    "models/yolo11n.onnx"
                ]
                for alt in alternatives:
                    if Path(alt).exists():
                        model_path = Path(alt)
                        break
            
            if not model_path.exists():
                self.logger.error(f"Model not found: {model_path}")
                return
            
            self.logger.info(f"Loading model: {model_path}")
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
            self.logger.info("Inference thread started")
            
            while self.running:
                if self.paused:
                    time.sleep(0.1)
                    continue
                
                start_time = time.perf_counter()
                
                ret, frame = cap.read()
                if not ret:
                    continue
                
                boxes, scores, class_ids = [], np.array([]), np.array([])
                tracks = []
                
                if self.detection_enabled:
                    # Detection
                    boxes, scores, class_ids = detector.detect(frame)
                    
                    # Tracking
                    if len(boxes) > 0:
                        tracks = tracker.update(boxes, scores, class_ids)
                    else:
                        tracks = tracker.update(
                            np.empty((0, 4)),
                            np.empty((0,)),
                            np.empty((0,), dtype=int)
                        )
                
                end_time = time.perf_counter()
                inference_time = (end_time - start_time) * 1000
                
                # Update metrics
                metrics.record_frame(inference_time)
                
                # System stats
                cpu_percent = psutil.cpu_percent(interval=0)
                memory = psutil.virtual_memory()
                
                gpu_percent = 0
                gpu_memory = 0
                if GPU_AVAILABLE:
                    try:
                        gpus = GPUtil.getGPUs()
                        if gpus:
                            gpu_percent = gpus[0].load * 100
                            gpu_memory = gpus[0].memoryUsed
                    except:
                        pass
                
                system_stats = {
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory.percent,
                    "memory_used_gb": memory.used / (1024**3),
                    "gpu_percent": gpu_percent,
                    "gpu_memory_mb": gpu_memory,
                }
                
                metrics_data = {
                    "fps": metrics.get_fps(),
                    "latency_ms": inference_time,
                    "num_detections": len(boxes),
                    "num_tracks": len(tracks),
                }
                
                # Emit
                self.frame_ready.emit(frame, tracks, metrics_data, system_stats)
                
        except Exception as e:
            self.logger.error(f"Inference thread error: {e}", exc_info=True)
        finally:
            if 'cap' in locals():
                cap.release()
            self.logger.info("Inference thread stopped")
    
    def stop(self):
        """Stop thread."""
        self.running = False
        self.wait()
    
    def toggle_pause(self):
        """Toggle pause."""
        self.paused = not self.paused
    
    def toggle_detection(self):
        """Toggle detection on/off."""
        self.detection_enabled = not self.detection_enabled
        return self.detection_enabled


class HUDOverlay(QWidget):
    """Transparent HUD overlay."""
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.frame = None
        self.tracks = []
        self.metrics = {}
        self.system_stats = {}
        self.detection_enabled = True
        self.show_help = False
        
        self.init_ui()
        
    def init_ui(self):
        """Initialize UI."""
        # Transparent background
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        
        # Size
        self.setGeometry(0, 0, self.config.camera.width, self.config.camera.height + 150)
        
        # Title
        self.setWindowTitle("Edge HUD JARVIS")
        
    def update_data(self, frame, tracks, metrics, system_stats):
        """Update display data."""
        self.frame = frame
        self.tracks = tracks
        self.metrics = metrics
        self.system_stats = system_stats
        self.update()
    
    def paintEvent(self, event):
        """Paint HUD overlay."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        if self.frame is None:
            return
        
        # Draw frame
        frame_display = self.draw_frame(self.frame.copy())
        
        # Convert to Qt
        h, w, ch = frame_display.shape
        bytes_per_line = ch * w
        from PySide6.QtGui import QImage, QPixmap
        q_img = QImage(frame_display.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_img.rgbSwapped())
        
        painter.drawPixmap(0, 0, pixmap)
        
        # Draw HUD overlays
        self.draw_hud(painter)
        
    def draw_frame(self, frame):
        """Draw on frame."""
        # Draw tracks
        for track in self.tracks:
            bbox = track["bbox"].astype(int)
            x1, y1, x2, y2 = bbox
            track_id = track["track_id"]
            
            # Color by ID
            color = (
                int((track_id * 67) % 255),
                int((track_id * 131) % 255),
                int((track_id * 211) % 255)
            )
            
            # Box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            
            # Label
            label = f"ID:{track_id}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(frame, label, (x1 + 2, y1 - 4), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Draw ROI polygons
        if self.config.roi.enabled and self.config.roi.regions:
            for region in self.config.roi.regions:
                if region.polygon:
                    pts = np.array(region.polygon, dtype=np.int32)
                    cv2.polylines(frame, [pts], True, (0, 255, 255), 2)
                    # Label
                    if len(region.polygon) > 0:
                        cx = int(np.mean([p[0] for p in region.polygon]))
                        cy = int(np.mean([p[1] for p in region.polygon]))
                        cv2.putText(frame, region.name, (cx, cy),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        return frame
    
    def draw_hud(self, painter):
        """Draw HUD info panel."""
        # Info panel background
        panel_h = 150
        panel_y = self.config.camera.height
        
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(20, 20, 20, 230)))
        painter.drawRect(0, panel_y, self.width(), panel_h)
        
        # Text settings
        font = QFont("Consolas", 10)
        painter.setFont(font)
        
        # Left column - Performance
        x1, y = 15, panel_y + 25
        
        # FPS
        fps = self.metrics.get("fps", 0)
        color = QColor(0, 255, 0) if fps > 25 else QColor(255, 165, 0) if fps > 15 else QColor(255, 0, 0)
        painter.setPen(color)
        painter.drawText(x1, y, f"FPS: {fps:.1f}")
        
        # Latency
        y += 20
        latency = self.metrics.get("latency_ms", 0)
        painter.setPen(QColor(100, 200, 255))
        painter.drawText(x1, y, f"Latency: {latency:.1f} ms")
        
        # Detections
        y += 20
        num_det = self.metrics.get("num_detections", 0)
        painter.setPen(QColor(255, 255, 100))
        painter.drawText(x1, y, f"Detections: {num_det}")
        
        # Tracks
        y += 20
        num_tracks = self.metrics.get("num_tracks", 0)
        painter.setPen(QColor(255, 100, 255))
        painter.drawText(x1, y, f"Tracks: {num_tracks}")
        
        # Center column - System
        x2, y = 200, panel_y + 25
        
        # CPU
        cpu = self.system_stats.get("cpu_percent", 0)
        painter.setPen(QColor(255, 200, 100))
        painter.drawText(x2, y, f"CPU: {cpu:.1f}%")
        
        # Memory
        y += 20
        mem = self.system_stats.get("memory_percent", 0)
        mem_gb = self.system_stats.get("memory_used_gb", 0)
        painter.setPen(QColor(100, 255, 200))
        painter.drawText(x2, y, f"RAM: {mem:.1f}% ({mem_gb:.1f} GB)")
        
        # GPU
        y += 20
        gpu = self.system_stats.get("gpu_percent", 0)
        gpu_mem = self.system_stats.get("gpu_memory_mb", 0)
        if GPU_AVAILABLE and gpu > 0:
            painter.setPen(QColor(100, 200, 255))
            painter.drawText(x2, y, f"GPU: {gpu:.1f}% ({gpu_mem:.0f} MB)")
        else:
            painter.setPen(QColor(150, 150, 150))
            painter.drawText(x2, y, "GPU: N/A")
        
        # Status
        y += 20
        status = "ACTIVE" if self.detection_enabled else "PAUSED"
        status_color = QColor(0, 255, 0) if self.detection_enabled else QColor(255, 100, 100)
        painter.setPen(status_color)
        painter.drawText(x2, y, f"Status: {status}")
        
        # Right column - Info
        x3, y = 450, panel_y + 25
        
        # Model
        painter.setPen(QColor(200, 200, 200))
        model_name = Path(self.config.yolo.model_path).name
        painter.drawText(x3, y, f"Model: {model_name}")
        
        # Resolution
        y += 20
        res = f"{self.config.camera.width}x{self.config.camera.height}"
        painter.drawText(x3, y, f"Resolution: {res}")
        
        # Provider
        y += 20
        painter.drawText(x3, y, "Provider: DirectML")
        
        # Time
        y += 20
        current_time = datetime.now().strftime("%H:%M:%S")
        painter.drawText(x3, y, f"Time: {current_time}")
        
        # Help text
        if self.show_help:
            self.draw_help(painter)
    
    def draw_help(self, painter):
        """Draw help overlay."""
        # Semi-transparent background
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 0, 0, 200)))
        painter.drawRect(50, 50, 400, 300)
        
        # Help text
        font = QFont("Consolas", 10)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        
        help_text = [
            "KEYBOARD SHORTCUTS",
            "",
            "Q / ESC    - Quit",
            "SPACE      - Pause/Resume detection",
            "H          - Toggle help",
            "S          - Screenshot",
            "R          - Record 10s clip",
            "F          - Fullscreen",
            "1-5        - Toggle HUD elements",
            "",
            "Press H to close help"
        ]
        
        y = 80
        for line in help_text:
            painter.drawText(70, y, line)
            y += 20
    
    def toggle_detection(self):
        """Toggle detection status."""
        self.detection_enabled = not self.detection_enabled
    
    def toggle_help(self):
        """Toggle help display."""
        self.show_help = not self.show_help
        self.update()


class HUDApplication(QMainWindow):
    """Main HUD application."""
    
    def __init__(self):
        super().__init__()
        
        # Load config
        self.config = load_config("config.example.yaml")
        self.logger = setup_logger(
            log_dir=self.config.logging.log_dir,
            level=self.config.logging.level
        )
        
        # Create HUD overlay
        self.hud = HUDOverlay(self.config)
        self.setCentralWidget(self.hud)
        
        # Create inference thread
        self.inference_thread = InferenceThread(self.config)
        self.inference_thread.frame_ready.connect(self.hud.update_data)
        
        # Window setup
        self.init_ui()
        
        # Start inference
        self.inference_thread.start()
        
        self.logger.info("HUD application started")
    
    def init_ui(self):
        """Initialize UI."""
        self.setWindowTitle("Edge HUD JARVIS")
        self.setGeometry(100, 100, 
                        self.config.camera.width, 
                        self.config.camera.height + 150)
        
        # Transparent
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )
    
    def keyPressEvent(self, event):
        """Handle keyboard."""
        if event.key() == Qt.Key_Q or event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() == Qt.Key_Space:
            self.inference_thread.toggle_pause()
            enabled = self.inference_thread.toggle_detection()
            self.hud.toggle_detection()
            self.logger.info(f"Detection {'enabled' if enabled else 'disabled'}")
        elif event.key() == Qt.Key_H:
            self.hud.toggle_help()
        elif event.key() == Qt.Key_S:
            self.take_screenshot()
        elif event.key() == Qt.Key_F:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
    
    def take_screenshot(self):
        """Take screenshot."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/screenshot_{timestamp}.jpg"
        
        if self.hud.frame is not None:
            Path("data").mkdir(exist_ok=True)
            cv2.imwrite(filename, self.hud.frame)
            self.logger.info(f"Screenshot saved: {filename}")
            print(f"[OK] Screenshot: {filename}")
    
    def closeEvent(self, event):
        """Handle close."""
        self.inference_thread.stop()
        self.logger.info("HUD application closed")
        event.accept()


def main():
    """Main entry point."""
    print("=" * 60)
    print("Edge HUD JARVIS - Production Transparent HUD")
    print("=" * 60)
    print("\nFeatures:")
    print("  - YOLO11n Detection + ByteTrack Tracking")
    print("  - DirectML GPU Acceleration")
    print("  - Real-time System Metrics (CPU/RAM/GPU)")
    print("  - Transparent Overlay Window")
    print("  - ROI Support")
    print("\nControls:")
    print("  Q/ESC - Quit")
    print("  SPACE - Pause/Resume")
    print("  H     - Help")
    print("  S     - Screenshot")
    print("  F     - Fullscreen")
    print("=" * 60)
    print()
    
    app = QApplication(sys.argv)
    window = HUDApplication()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
