"""Quick test inference script."""
import sys
import time
import cv2
import numpy as np
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.cv.yolo11 import YOLO11Detector

def create_test_image():
    """Create a test image with some shapes."""
    img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
    
    # Draw some rectangles (simulate objects)
    cv2.rectangle(img, (100, 100), (200, 200), (255, 0, 0), -1)
    cv2.rectangle(img, (300, 300), (400, 400), (0, 255, 0), -1)
    cv2.rectangle(img, (450, 150), (550, 250), (0, 0, 255), -1)
    
    # Add some text
    cv2.putText(img, "Test Image", (250, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    return img

def main():
    print("=" * 60)
    print("YOLO11 DirectML Inference Test")
    print("=" * 60)
    
    # Check model exists
    model_path = Path("models/yolo11n_fp16.onnx")
    if not model_path.exists():
        print(f"❌ Model not found: {model_path}")
        print("Please run: python scripts/export_yolo11.py")
        return
    
    print(f"\n✓ Model found: {model_path}")
    print(f"  Size: {model_path.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Initialize detector
    print("\n[1/4] Initializing YOLO11 detector...")
    try:
        detector = YOLO11Detector(
            model_path=str(model_path),
            providers=['DmlExecutionProvider', 'CPUExecutionProvider']
        )
        print("✓ Detector initialized")
        print(f"  Providers: {detector.session.get_providers()}")
    except Exception as e:
        print(f"❌ Failed to initialize detector: {e}")
        return
    
    # Create test image
    print("\n[2/4] Creating test image...")
    test_img = create_test_image()
    print(f"✓ Test image created: {test_img.shape}")
    
    # Warmup
    print("\n[3/4] Warming up (10 iterations)...")
    for i in range(10):
        _ = detector.detect(test_img)
        print(f"  Warmup {i+1}/10...", end='\r')
    print("✓ Warmup completed" + " " * 20)
    
    # Benchmark
    print("\n[4/4] Running inference (100 iterations)...")
    latencies = []
    
    for i in range(100):
        start = time.perf_counter()
        boxes, scores, class_ids = detector.detect(test_img)
        end = time.perf_counter()
        
        latency_ms = (end - start) * 1000
        latencies.append(latency_ms)
        
        if (i + 1) % 25 == 0:
            print(f"  Progress: {i+1}/100...")
    
    # Results
    latencies = np.array(latencies)
    print("\n" + "=" * 60)
    print("INFERENCE RESULTS")
    print("=" * 60)
    print(f"Detections: {len(boxes)} objects")
    if len(boxes) > 0:
        print(f"  Boxes: {boxes[:3]}")  # Show first 3
        print(f"  Scores: {scores[:3]}")
        print(f"  Classes: {class_ids[:3]}")
    
    print(f"\nPerformance Metrics (100 iterations):")
    print(f"  Mean latency:   {latencies.mean():.2f} ms")
    print(f"  Median latency: {np.median(latencies):.2f} ms")
    print(f"  P95 latency:    {np.percentile(latencies, 95):.2f} ms")
    print(f"  Min latency:    {latencies.min():.2f} ms")
    print(f"  Max latency:    {latencies.max():.2f} ms")
    print(f"  Throughput:     {1000 / latencies.mean():.2f} FPS")
    
    print("\n" + "=" * 60)
    print("✅ Test completed successfully!")
    print("=" * 60)
    
    # Save test image with detections
    output_path = Path("data/test_output.jpg")
    output_path.parent.mkdir(exist_ok=True, parents=True)
    
    # Draw detections
    output_img = test_img.copy()
    for box, score, class_id in zip(boxes, scores, class_ids):
        x1, y1, x2, y2 = map(int, box)
        cv2.rectangle(output_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        label = f"ID:{class_id} {score:.2f}"
        cv2.putText(output_img, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    
    cv2.imwrite(str(output_path), output_img)
    print(f"\n💾 Output saved to: {output_path}")

if __name__ == "__main__":
    main()
