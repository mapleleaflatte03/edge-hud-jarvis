"""Quick webcam test with YOLO11 + ByteTrack."""
import sys
import time
import cv2
import numpy as np
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.cv.yolo11 import YOLO11Detector
from src.cv.bytetrack import ByteTracker

def main():
    print("=" * 60)
    print("YOLO11 + ByteTrack Webcam Demo")
    print("=" * 60)
    print("\nControls:")
    print("  'q' - Quit")
    print("  's' - Screenshot")
    print("  SPACE - Pause/Resume")
    print()
    
    # Check model
    model_path = Path("models/yolo11n_fp16_true.onnx")
    if not model_path.exists():
        print(f"[X] Model not found: {model_path}")
        print("Using fallback model...")
        model_path = Path("models/yolo11n_fp16.onnx")
        if not model_path.exists():
            print("[X] No models available!")
            return
    
    print(f"[OK] Using model: {model_path.name}")
    print(f"     Size: {model_path.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Initialize detector
    print("\n[1/3] Initializing YOLO11 detector...")
    detector = YOLO11Detector(
        model_path=str(model_path),
        providers=['DmlExecutionProvider', 'CPUExecutionProvider']
    )
    print(f"[OK] Detector ready (Provider: {detector.session.get_providers()[0]})")
    
    # Initialize tracker
    print("\n[2/3] Initializing ByteTrack tracker...")
    tracker = ByteTracker()
    print("[OK] Tracker ready")
    
    # Open webcam
    print("\n[3/3] Opening webcam...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[X] Failed to open webcam!")
        return
    
    # Set resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[OK] Webcam opened: {actual_width}x{actual_height}")
    
    print("\n" + "=" * 60)
    print("Starting inference... Press 'q' to quit")
    print("=" * 60 + "\n")
    
    # FPS calculation
    fps_values = []
    frame_count = 0
    paused = False
    
    try:
        while True:
            if not paused:
                ret, frame = cap.read()
                if not ret:
                    print("[!] Failed to read frame")
                    break
                
                start_time = time.perf_counter()
                
                # Detection
                boxes, scores, class_ids = detector.detect(frame)
                
                # Tracking
                if len(boxes) > 0:
                    tracked_objects = tracker.update(boxes, scores, class_ids)
                else:
                    tracked_objects = tracker.update(
                        np.empty((0, 4)), 
                        np.empty((0,)), 
                        np.empty((0,), dtype=int)
                    )
                
                end_time = time.perf_counter()
                
                # Calculate FPS
                fps = 1.0 / (end_time - start_time)
                fps_values.append(fps)
                if len(fps_values) > 30:
                    fps_values.pop(0)
                avg_fps = np.mean(fps_values)
                
                # Draw results
                display_frame = frame.copy()
                
                # Draw tracked objects
                for track_dict in tracked_objects:
                    bbox = track_dict["bbox"]
                    track_id = track_dict["track_id"]
                    x1, y1, x2, y2 = map(int, bbox)
                    
                    # Color based on track ID
                    color = (
                        int((track_id * 67) % 255),
                        int((track_id * 131) % 255),
                        int((track_id * 211) % 255)
                    )
                    
                    # Draw box
                    cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
                    
                    # Label
                    label = f"ID: {track_id}"
                    cv2.putText(display_frame, label, (x1, y1 - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
                # Draw info overlay
                info_bg = np.zeros((100, display_frame.shape[1], 3), dtype=np.uint8)
                info_bg[:] = (40, 40, 40)
                
                cv2.putText(info_bg, f"FPS: {avg_fps:.1f}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(info_bg, f"Detections: {len(boxes)}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                cv2.putText(info_bg, f"Tracks: {len(tracked_objects)}", (10, 85),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                
                cv2.putText(info_bg, f"Model: {model_path.name}", (300, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                cv2.putText(info_bg, f"Resolution: {actual_width}x{actual_height}", (300, 55),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                cv2.putText(info_bg, f"Provider: DirectML", (300, 80),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                
                # Combine
                display_frame = np.vstack([info_bg, display_frame])
                
                frame_count += 1
            
            # Show frame
            cv2.imshow('YOLO11 + ByteTrack - Edge HUD JARVIS', display_frame)
            
            # Handle keys
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\n[!] Quit requested")
                break
            elif key == ord('s'):
                screenshot_path = f"data/screenshot_{int(time.time())}.jpg"
                cv2.imwrite(screenshot_path, display_frame)
                print(f"[OK] Screenshot saved: {screenshot_path}")
            elif key == ord(' '):
                paused = not paused
                print(f"[!] {'Paused' if paused else 'Resumed'}")
    
    except KeyboardInterrupt:
        print("\n[!] Interrupted by user")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
        print("\n" + "=" * 60)
        print("SESSION SUMMARY")
        print("=" * 60)
        print(f"Total frames: {frame_count}")
        if fps_values:
            print(f"Average FPS: {np.mean(fps_values):.2f}")
            print(f"FPS range: {np.min(fps_values):.2f} - {np.max(fps_values):.2f}")
        print("=" * 60)

if __name__ == "__main__":
    main()
