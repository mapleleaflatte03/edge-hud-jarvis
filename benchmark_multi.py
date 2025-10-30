"""Benchmark YOLO11 with different configurations."""
import sys
import time
import cv2
import numpy as np
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.cv.yolo11 import YOLO11Detector

def create_test_image(size):
    """Create test image with specified size."""
    img = np.random.randint(0, 255, (size, size, 3), dtype=np.uint8)
    
    # Draw some shapes
    cv2.rectangle(img, (int(size*0.15), int(size*0.15)), 
                  (int(size*0.31), int(size*0.31)), (255, 0, 0), -1)
    cv2.rectangle(img, (int(size*0.47), int(size*0.47)), 
                  (int(size*0.63), int(size*0.63)), (0, 255, 0), -1)
    cv2.rectangle(img, (int(size*0.70), int(size*0.23)), 
                  (int(size*0.86), int(size*0.39)), (0, 0, 255), -1)
    
    return img

def benchmark_model(model_path, input_size, num_iterations=100, warmup=10):
    """Benchmark a model with specific input size."""
    print(f"\n{'='*60}")
    print(f"Benchmarking: {Path(model_path).name}")
    print(f"Input size: {input_size}x{input_size}")
    print(f"{'='*60}")
    
    # Check model exists
    if not Path(model_path).exists():
        print(f"[X] Model not found: {model_path}")
        return None
    
    model_size_mb = Path(model_path).stat().st_size / 1024 / 1024
    print(f"Model size: {model_size_mb:.2f} MB")
    
    # Initialize detector
    try:
        detector = YOLO11Detector(
            model_path=model_path,
            providers=['DmlExecutionProvider', 'CPUExecutionProvider'],
            input_size=input_size
        )
        print(f"[OK] Detector initialized")
        print(f"  Provider: {detector.session.get_providers()[0]}")
    except Exception as e:
        print(f"[FAIL] Failed: {e}")
        return None
    
    # Create test image
    test_img = create_test_image(input_size)
    
    # Warmup
    print(f"\nWarming up ({warmup} iterations)...")
    for _ in range(warmup):
        _ = detector.detect(test_img)
    print("[OK] Warmup done")
    
    # Benchmark
    print(f"\nBenchmarking ({num_iterations} iterations)...")
    latencies = []
    
    for i in range(num_iterations):
        start = time.perf_counter()
        boxes, scores, class_ids = detector.detect(test_img)
        end = time.perf_counter()
        
        latency_ms = (end - start) * 1000
        latencies.append(latency_ms)
        
        if (i + 1) % 25 == 0:
            print(f"  Progress: {i+1}/{num_iterations}")
    
    latencies = np.array(latencies)
    
    results = {
        'model': Path(model_path).name,
        'input_size': input_size,
        'model_size_mb': model_size_mb,
        'mean_ms': latencies.mean(),
        'median_ms': np.median(latencies),
        'p95_ms': np.percentile(latencies, 95),
        'min_ms': latencies.min(),
        'max_ms': latencies.max(),
        'fps': 1000 / latencies.mean(),
        'detections': len(boxes)
    }
    
    return results

def print_results(results_list):
    """Print comparison table."""
    print("\n" + "=" * 80)
    print("BENCHMARK RESULTS COMPARISON")
    print("=" * 80)
    print(f"{'Model':<30} {'Size':<8} {'Input':<8} {'Mean':<10} {'FPS':<10} {'Dets':<6}")
    print("-" * 80)
    
    for r in results_list:
        if r is None:
            continue
        print(f"{r['model']:<30} {r['model_size_mb']:>6.2f}MB {r['input_size']:>6}px "
              f"{r['mean_ms']:>8.2f}ms {r['fps']:>8.2f} {r['detections']:>5}")
    
    print("=" * 80)
    
    # Detailed stats
    print("\nDETAILED STATISTICS")
    print("=" * 80)
    for r in results_list:
        if r is None:
            continue
        print(f"\n{r['model']} @ {r['input_size']}x{r['input_size']}:")
        print(f"  Mean:   {r['mean_ms']:.2f} ms  ({r['fps']:.2f} FPS)")
        print(f"  Median: {r['median_ms']:.2f} ms")
        print(f"  P95:    {r['p95_ms']:.2f} ms")
        print(f"  Range:  {r['min_ms']:.2f} - {r['max_ms']:.2f} ms")
        print(f"  Dets:   {r['detections']} objects")

def main():
    print("=" * 80)
    print("YOLO11 MULTI-CONFIGURATION BENCHMARK")
    print("=" * 80)
    
    # Test configurations
    # Note: Models have fixed input size 640x640, can't test different resolutions
    configs = [
        # Original FP32 (simplified but still FP32)
        ("models/yolo11n_fp16.onnx", 640),
        
        # True FP16
        ("models/yolo11n_fp16_true.onnx", 640),
    ]
    
    results = []
    
    for model_path, input_size in configs:
        result = benchmark_model(model_path, input_size, num_iterations=100, warmup=10)
        results.append(result)
        time.sleep(1)  # Cool down
    
    print_results(results)
    
    # Find best
    valid_results = [r for r in results if r is not None]
    if valid_results:
        best_fps = max(valid_results, key=lambda x: x['fps'])
        print("\n" + "=" * 80)
        print("[WINNER] BEST CONFIGURATION")
        print("=" * 80)
        print(f"Model: {best_fps['model']}")
        print(f"Input: {best_fps['input_size']}x{best_fps['input_size']}")
        print(f"FPS:   {best_fps['fps']:.2f}")
        print(f"Latency: {best_fps['mean_ms']:.2f} ms")
        print("=" * 80)

if __name__ == "__main__":
    main()
