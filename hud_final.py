"""FINAL PRODUCTION HUD - All Features Integrated."""
import sys
import cv2
import numpy as np
import psutil
import time
from pathlib import Path
from datetime import datetime
from collections import deque
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QMessageBox
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QPoint
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QBrush

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.cv.yolo11 import YOLO11Detector
from src.cv.bytetrack import ByteTracker
from src.core.config import load_config
from src.core.logger import setup_logger
from src.core.metrics import MetricsCollector
from src.voice.voice_control import VoiceController

try:
    import GPUtil
    GPU_AVAILABLE = True
except:
    GPU_AVAILABLE = False


class InferenceThread(QThread):
    """Inference thread with video recording."""
    
    frame_ready = Signal(np.ndarray, list, dict, dict)
    status_message = Signal(str)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.running = False
        self.paused = False
        self.detection_enabled = True
        self.logger = setup_logger()
        self.recording = False
        self.record_buffer = deque(maxlen=300)  # 10s @ 30fps
        
    def run(self):
        """Main loop."""
        try:
            # Camera
            cap = cv2.VideoCapture(self.config.camera.index)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.camera.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.camera.height)
            
            if not cap.isOpened():
                self.status_message.emit("ERROR: Failed to open camera")
                return
            
            # Find model (prefer FP16 true) with absolute paths
            script_dir = Path(__file__).parent
            model_path = Path(self.config.yolo.model_path)
            
            if not model_path.is_absolute():
                model_path = script_dir / model_path
            
            if not model_path.exists():
                # Try alternatives
                for alt in ["models/yolo11n_fp16_true.onnx", "models/yolo11n_fp16.onnx", "models/yolo11n.onnx"]:
                    alt_path = script_dir / alt
                    if alt_path.exists():
                        model_path = alt_path
                        self.logger.info(f"Using alternative model: {alt}")
                        break
            
            if not model_path.exists():
                self.status_message.emit(f"ERROR: Model not found")
                return
            
            self.status_message.emit(f"Loading {model_path.name}...")
            
            # Detector
            detector = YOLO11Detector(
                model_path=str(model_path),
                conf_threshold=self.config.yolo.conf_threshold,
                iou_threshold=self.config.yolo.iou_threshold,
            )
            
            # Tracker
            tracker = ByteTracker(
                track_thresh=self.config.tracker.track_thresh,
                match_thresh=self.config.tracker.match_thresh,
                track_buffer=self.config.tracker.track_buffer,
            )
            
            # Metrics
            metrics = MetricsCollector()
            
            self.running = True
            self.status_message.emit("Ready")
            
            while self.running:
                if self.paused:
                    time.sleep(0.1)
                    continue
                
                start_time = time.perf_counter()
                
                ret, frame = cap.read()
                if not ret:
                    continue
                
                # Buffer for recording
                self.record_buffer.append(frame.copy())
                
                boxes, scores, class_ids = [], np.array([]), np.array([])
                tracks = []
                
                if self.detection_enabled:
                    boxes, scores, class_ids = detector.detect(frame)
                    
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
                
                metrics.record_frame(inference_time)
                
                # System stats
                cpu = psutil.cpu_percent(interval=0)
                mem = psutil.virtual_memory()
                gpu, gpu_mem = 0, 0
                
                if GPU_AVAILABLE:
                    try:
                        gpus = GPUtil.getGPUs()
                        if gpus:
                            gpu = gpus[0].load * 100
                            gpu_mem = gpus[0].memoryUsed
                    except:
                        pass
                
                system_stats = {
                    "cpu_percent": cpu,
                    "memory_percent": mem.percent,
                    "memory_used_gb": mem.used / (1024**3),
                    "gpu_percent": gpu,
                    "gpu_memory_mb": gpu_mem,
                }
                
                metrics_data = {
                    "fps": metrics.get_fps(),
                    "latency_ms": inference_time,
                    "num_detections": len(boxes),
                    "num_tracks": len(tracks),
                }
                
                self.frame_ready.emit(frame, tracks, metrics_data, system_stats)
                
        except Exception as e:
            self.logger.error(f"Inference error: {e}", exc_info=True)
            self.status_message.emit(f"ERROR: {str(e)}")
        finally:
            if 'cap' in locals():
                cap.release()
    
    def stop(self):
        self.running = False
        self.wait()
    
    def toggle_pause(self):
        self.paused = not self.paused
        return self.paused
    
    def toggle_detection(self):
        self.detection_enabled = not self.detection_enabled
        return self.detection_enabled
    
    def save_clip(self):
        """Save recent 10s clip."""
        if len(self.record_buffer) == 0:
            return None
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/clip_{timestamp}.mp4"
        Path("data").mkdir(exist_ok=True)
        
        try:
            # Copy buffer to avoid mutation during iteration
            frames = list(self.record_buffer)
            if len(frames) == 0:
                return None
            
            h, w = frames[0].shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(filename, fourcc, 30.0, (w, h))
            
            for frame in frames:
                out.write(frame)
            
            out.release()
            return filename
        except Exception as e:
            self.logger.error(f"Save clip error: {e}")
            return None


class HUDOverlay(QWidget):
    """HUD overlay."""
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.frame = None
        self.tracks = []
        self.metrics = {}
        self.system_stats = {}
        self.detection_enabled = True
        self.show_help = False
        self.voice_enabled = False
        self.voice_feedback = None  # Voice command feedback message
        self.voice_feedback_time = 0
        
        self.init_ui()
        
    def init_ui(self):
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setGeometry(0, 0, self.config.camera.width, self.config.camera.height + 150)
        self.setWindowTitle("Edge HUD JARVIS")
        
    def update_data(self, frame, tracks, metrics, system_stats):
        self.frame = frame
        self.tracks = tracks
        self.metrics = metrics
        self.system_stats = system_stats
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        if self.frame is None:
            return
        
        # Draw frame with overlays
        frame_display = self.draw_frame(self.frame.copy())
        
        h, w, ch = frame_display.shape
        from PySide6.QtGui import QImage, QPixmap
        q_img = QImage(frame_display.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_img.rgbSwapped())
        painter.drawPixmap(0, 0, pixmap)
        
        # HUD panel
        self.draw_hud(painter)
        
        # Voice feedback (if recent)
        if self.voice_feedback:
            import time
            elapsed = time.time() - self.voice_feedback_time
            if elapsed < 3.0:  # Show for 3 seconds
                # Fade out effect
                alpha = int(255 * (1 - elapsed / 3.0))
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(0, 0, 0, min(200, alpha))))
                
                # Message box at top center
                msg_width = 400
                msg_height = 60
                msg_x = (self.width() - msg_width) // 2
                msg_y = 50
                
                painter.drawRoundedRect(msg_x, msg_y, msg_width, msg_height, 10, 10)
                
                # Message text
                font = QFont("Consolas", 14, QFont.Bold)
                painter.setFont(font)
                painter.setPen(QColor(0, 255, 100, alpha))
                
                painter.drawText(msg_x, msg_y, msg_width, msg_height, 
                               Qt.AlignCenter, self.voice_feedback)
            else:
                self.voice_feedback = None
        
        if self.show_help:
            self.draw_help(painter)
    
    def draw_frame(self, frame):
        # Draw tracks
        for track in self.tracks:
            bbox = track["bbox"].astype(int)
            x1, y1, x2, y2 = bbox
            tid = track["track_id"]
            
            color = (
                int((tid * 67) % 255),
                int((tid * 131) % 255),
                int((tid * 211) % 255)
            )
            
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            label = f"ID:{tid}"
            cv2.putText(frame, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # ROI
        if self.config.roi.enabled and self.config.roi.regions:
            for region in self.config.roi.regions:
                if region.polygon:
                    pts = np.array(region.polygon, dtype=np.int32)
                    cv2.polylines(frame, [pts], True, (0, 255, 255), 2)
        
        return frame
    
    def draw_hud(self, painter):
        panel_h = 150
        panel_y = self.config.camera.height
        
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(20, 20, 20, 230)))
        painter.drawRect(0, panel_y, self.width(), panel_h)
        
        font = QFont("Consolas", 10)
        painter.setFont(font)
        
        # Left column
        x1, y = 15, panel_y + 25
        
        fps = self.metrics.get("fps", 0)
        color = QColor(0, 255, 0) if fps > 25 else QColor(255, 165, 0) if fps > 15 else QColor(255, 0, 0)
        painter.setPen(color)
        painter.drawText(x1, y, f"FPS: {fps:.1f}")
        
        y += 20
        painter.setPen(QColor(100, 200, 255))
        painter.drawText(x1, y, f"Latency: {self.metrics.get('latency_ms', 0):.1f} ms")
        
        y += 20
        painter.setPen(QColor(255, 255, 100))
        painter.drawText(x1, y, f"Detections: {self.metrics.get('num_detections', 0)}")
        
        y += 20
        painter.setPen(QColor(255, 100, 255))
        painter.drawText(x1, y, f"Tracks: {self.metrics.get('num_tracks', 0)}")
        
        # Center column
        x2, y = 200, panel_y + 25
        
        painter.setPen(QColor(255, 200, 100))
        painter.drawText(x2, y, f"CPU: {self.system_stats.get('cpu_percent', 0):.1f}%")
        
        y += 20
        mem = self.system_stats.get('memory_percent', 0)
        mem_gb = self.system_stats.get('memory_used_gb', 0)
        painter.setPen(QColor(100, 255, 200))
        painter.drawText(x2, y, f"RAM: {mem:.1f}% ({mem_gb:.1f} GB)")
        
        y += 20
        gpu = self.system_stats.get('gpu_percent', 0)
        if GPU_AVAILABLE and gpu > 0:
            painter.setPen(QColor(100, 200, 255))
            painter.drawText(x2, y, f"GPU: {gpu:.1f}%")
        else:
            painter.setPen(QColor(150, 150, 150))
            painter.drawText(x2, y, "GPU: N/A")
        
        y += 20
        status = "ACTIVE" if self.detection_enabled else "PAUSED"
        status_color = QColor(0, 255, 0) if self.detection_enabled else QColor(255, 100, 100)
        painter.setPen(status_color)
        painter.drawText(x2, y, f"Status: {status}")
        
        # Right column
        x3, y = 450, panel_y + 25
        
        painter.setPen(QColor(200, 200, 200))
        model_name = Path(self.config.yolo.model_path).name
        if len(model_name) > 20:
            model_name = model_name[:17] + "..."
        painter.drawText(x3, y, f"Model: {model_name}")
        
        y += 20
        painter.drawText(x3, y, f"Res: {self.config.camera.width}x{self.config.camera.height}")
        
        y += 20
        painter.drawText(x3, y, "Provider: DirectML")
        
        y += 20
        painter.drawText(x3, y, f"Time: {datetime.now().strftime('%H:%M:%S')}")
        
        # Voice status with blink effect if active
        y += 20
        if self.voice_enabled:
            # Blink green when voice active
            import time
            blink = int(time.time() * 2) % 2 == 0
            voice_color = QColor(0, 255, 0) if blink else QColor(0, 200, 0)
            painter.setPen(voice_color)
            voice_status = "🎤 ON"
        else:
            painter.setPen(QColor(100, 100, 100))
            voice_status = "Voice: OFF"
        painter.drawText(x3, y, voice_status)
    
    def draw_help(self, painter):
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 0, 0, 200)))
        painter.drawRect(50, 50, 500, 400)
        
        font = QFont("Consolas", 10)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        
        help_text = [
            "EDGE HUD JARVIS - CONTROLS",
            "",
            "KEYBOARD:",
            "  Q / ESC     - Quit",
            "  SPACE       - Pause/Resume",
            "  H           - This help",
            "  S           - Screenshot",
            "  R           - Record 10s clip",
            "  V           - Toggle voice control",
            "  F           - Fullscreen",
            "",
            "VOICE COMMANDS (Vietnamese):",
            "  'bat phat hien'  - Enable detection",
            "  'tat phat hien'  - Disable detection",
            "  'chup anh'       - Screenshot",
            "  'luu clip'       - Save clip",
            "  'tam dung'       - Pause",
            "  'tiep tuc'       - Resume",
            "",
            "Press H to close"
        ]
        
        y = 80
        for line in help_text:
            painter.drawText(70, y, line)
            y += 20
    
    def toggle_detection(self):
        self.detection_enabled = not self.detection_enabled
    
    def toggle_help(self):
        self.show_help = not self.show_help
        self.update()
    
    def set_voice_status(self, enabled):
        self.voice_enabled = enabled
        self.update()
    
    def show_voice_feedback(self, message):
        """Show voice command feedback on screen."""
        import time
        self.voice_feedback = message
        self.voice_feedback_time = time.time()
        self.update()


class FinalHUDApplication(QMainWindow):
    """Final production HUD."""
    
    def __init__(self):
        super().__init__()
        
        # Load config with fallback
        script_dir = Path(__file__).parent
        config_path = script_dir / "config.example.yaml"
        
        if config_path.exists():
            self.config = load_config(str(config_path))
        else:
            self.config = load_config("config.example.yaml")
        
        self.logger = setup_logger(
            log_dir=self.config.logging.log_dir,
            level=self.config.logging.level
        )
        
        self.hud = HUDOverlay(self.config)
        self.setCentralWidget(self.hud)
        
        self.inference_thread = InferenceThread(self.config)
        self.inference_thread.frame_ready.connect(self.hud.update_data)
        self.inference_thread.status_message.connect(self.on_status_message)
        
        # Voice control (optional)
        self.voice_controller = None
        
        self.init_ui()
        self.inference_thread.start()
        
        self.logger.info("Final HUD application started")
    
    def init_ui(self):
        self.setWindowTitle("Edge HUD JARVIS")
        self.setGeometry(100, 100, 
                        self.config.camera.width, 
                        self.config.camera.height + 150)
        
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )
    
    def toggle_voice(self):
        """Toggle voice control."""
        if self.voice_controller is None:
            try:
                self.logger.info("Initializing voice controller...")
                self.voice_controller = VoiceController(
                    model_size="small",
                    device="cpu",
                    compute_type="int8"
                )
                
                # Register callbacks with UI sync
                def enable_detection():
                    self.inference_thread.detection_enabled = True
                    self.hud.detection_enabled = True
                    self.hud.show_voice_feedback("🟢 DETECTION ENABLED")
                    self.logger.info("🟢 Detection ENABLED (voice)")
                
                def disable_detection():
                    self.inference_thread.detection_enabled = False
                    self.hud.detection_enabled = False
                    self.hud.show_voice_feedback("🔴 DETECTION DISABLED")
                    self.logger.info("🔴 Detection DISABLED (voice)")
                
                def pause_detection():
                    self.inference_thread.paused = True
                    self.inference_thread.detection_enabled = False
                    self.hud.detection_enabled = False
                    self.hud.show_voice_feedback("⏸️ PAUSED")
                    self.logger.info("⏸️ PAUSED (voice)")
                
                def resume_detection():
                    self.inference_thread.paused = False
                    self.inference_thread.detection_enabled = True
                    self.hud.detection_enabled = True
                    self.hud.show_voice_feedback("▶️ RESUMED")
                    self.logger.info("▶️ RESUMED (voice)")
                
                def voice_screenshot():
                    self.hud.show_voice_feedback("📸 SCREENSHOT")
                    self.take_screenshot()
                
                def voice_clip():
                    self.hud.show_voice_feedback("🎥 RECORDING 10s")
                    self.save_clip()
                
                self.voice_controller.register_command("enable_detection", enable_detection)
                self.voice_controller.register_command("disable_detection", disable_detection)
                self.voice_controller.register_command("take_screenshot", voice_screenshot)
                self.voice_controller.register_command("save_clip", voice_clip)
                self.voice_controller.register_command("save_clip_10s", voice_clip)
                self.voice_controller.register_command("pause", pause_detection)
                self.voice_controller.register_command("resume", resume_detection)
                self.voice_controller.register_command("quit", self.close)
                
                self.voice_controller.start()
                self.hud.set_voice_status(True)
                self.logger.info("Voice control enabled")
                
            except Exception as e:
                self.logger.error(f"Failed to start voice: {e}")
                QMessageBox.warning(self, "Voice Error", f"Failed to start voice: {e}")
        else:
            self.voice_controller.stop()
            self.voice_controller = None
            self.hud.set_voice_status(False)
            self.logger.info("Voice control disabled")
    
    def on_status_message(self, msg):
        self.logger.info(f"Status: {msg}")
        if "ERROR" in msg:
            QMessageBox.critical(self, "Error", msg)
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Q or event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() == Qt.Key_Space:
            paused = self.inference_thread.toggle_pause()
            self.inference_thread.toggle_detection()
            self.hud.toggle_detection()
            self.logger.info(f"{'Paused' if paused else 'Resumed'}")
        elif event.key() == Qt.Key_H:
            self.hud.toggle_help()
        elif event.key() == Qt.Key_S:
            self.take_screenshot()
        elif event.key() == Qt.Key_R:
            self.save_clip()
        elif event.key() == Qt.Key_V:
            self.toggle_voice()
        elif event.key() == Qt.Key_F:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
    
    def take_screenshot(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/screenshot_{timestamp}.jpg"
        
        if self.hud.frame is not None:
            Path("data").mkdir(exist_ok=True)
            cv2.imwrite(filename, self.hud.frame)
            self.logger.info(f"Screenshot: {filename}")
            print(f"[OK] Screenshot saved: {filename}")
    
    def save_clip(self):
        filename = self.inference_thread.save_clip()
        if filename:
            self.logger.info(f"Clip saved: {filename}")
            print(f"[OK] Clip saved: {filename}")
        else:
            self.logger.warning("Failed to save clip")
    
    def closeEvent(self, event):
        self.inference_thread.stop()
        if self.voice_controller:
            self.voice_controller.stop()
        self.logger.info("Application closed")
        event.accept()


def main():
    print("=" * 70)
    print("  EDGE HUD JARVIS - FINAL PRODUCTION VERSION")
    print("=" * 70)
    print("\nFeatures:")
    print("  [OK] YOLO11n Detection + ByteTrack Tracking")
    print("  [OK] DirectML GPU Acceleration (FP16)")
    print("  [OK] Real-time System Metrics (CPU/RAM/GPU)")
    print("  [OK] Transparent Overlay Window")
    print("  [OK] Voice Control (Vietnamese)")
    print("  [OK] Video Recording (10s clips)")
    print("  [OK] ROI Support")
    print("\nControls:")
    print("  Q/ESC - Quit       | S - Screenshot | R - Record")
    print("  SPACE - Pause      | H - Help       | V - Voice")
    print("  F     - Fullscreen")
    print("\nVoice Commands:")
    print("  'bat/tat phat hien', 'chup anh', 'luu clip'")
    print("=" * 70)
    print()
    
    app = QApplication(sys.argv)
    window = FinalHUDApplication()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
