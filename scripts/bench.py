"""Benchmark script for YOLO11 + Depth-Anything v2."""
import sys
import json
import time
import psutil
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cv.yolo11 import YOLO11Detector
from src.cv.depth_anything import DepthAnythingV2
from src.io.camera import Camera
from src.io.video_writer import VideoWriter
from src.core.config import load_config
from src.core.metrics import MetricsCollector


def benchmark_yolo11(detector, camera, config, num_frames=200):
    """Benchmark YOLO11 detection."""
    print("\n" + "=" * 60)
    print("Benchmarking YOLO11 Detection")
    print("=" * 60)
    
    metrics = MetricsCollector()
    latencies = []
    
    # Warmup
    print(f"Warming up ({config.benchmark.warmup_frames} frames)...")
    for _ in range(config.benchmark.warmup_frames):
        ret, frame = camera.read()
        if ret:
            _ = detector.detect(frame)
    
    # Benchmark
    print(f"Running benchmark ({num_frames} frames)...")
    for i in range(num_frames):
        ret, frame = camera.read()
        if not ret:
            continue
        
        # Measure inference time
        start = time.perf_counter()
        boxes, scores, class_ids = detector.detect(frame)
        end = time.perf_counter()
        
        latency_ms = (end - start) * 1000
        latencies.append(latency_ms)
        metrics.record_frame(latency_ms)
        
        # Record system usage
        cpu_percent = psutil.cpu_percent(interval=0)
        metrics.record_cpu_usage(cpu_percent)
        
        if (i + 1) % 50 == 0:
            print(f"  Processed {i + 1}/{num_frames} frames...")
    
    summary = metrics.get_summary()
    
    print("\nYOLO11 Results:")
    print(f"  FPS: {summary['fps']:.2f}")
    print(f"  Latency (mean): {summary['latency']['mean']:.2f} ms")
    print(f"  Latency (p50): {summary['latency']['p50']:.2f} ms")
    print(f"  Latency (p95): {summary['latency']['p95']:.2f} ms")
    print(f"  CPU usage (mean): {summary['cpu']['mean']:.1f}%")
    
    return {
        "fps": summary['fps'],
        "latency_ms": summary['latency'],
        "cpu_usage": summary['cpu'],
        "resolution": f"{config.camera.width}x{config.camera.height}",
    }


def benchmark_depth(depth_estimator, camera, config, num_frames=200):
    """Benchmark Depth-Anything v2."""
    print("\n" + "=" * 60)
    print("Benchmarking Depth-Anything v2")
    print("=" * 60)
    
    metrics = MetricsCollector()
    latencies = []
    
    # Warmup
    print(f"Warming up ({config.benchmark.warmup_frames} frames)...")
    for _ in range(config.benchmark.warmup_frames):
        ret, frame = camera.read()
        if ret:
            _ = depth_estimator.estimate(frame)
    
    # Benchmark
    print(f"Running benchmark ({num_frames} frames)...")
    for i in range(num_frames):
        ret, frame = camera.read()
        if not ret:
            continue
        
        # Measure inference time
        start = time.perf_counter()
        depth_map = depth_estimator.estimate(frame)
        end = time.perf_counter()
        
        latency_ms = (end - start) * 1000
        latencies.append(latency_ms)
        metrics.record_frame(latency_ms)
        
        # Record system usage
        cpu_percent = psutil.cpu_percent(interval=0)
        metrics.record_cpu_usage(cpu_percent)
        
        if (i + 1) % 50 == 0:
            print(f"  Processed {i + 1}/{num_frames} frames...")
    
    summary = metrics.get_summary()
    
    print("\nDepth-Anything v2 Results:")
    print(f"  FPS: {summary['fps']:.2f}")
    print(f"  Latency (mean): {summary['latency']['mean']:.2f} ms")
    print(f"  Latency (p50): {summary['latency']['p50']:.2f} ms")
    print(f"  Latency (p95): {summary['latency']['p95']:.2f} ms")
    print(f"  CPU usage (mean): {summary['cpu']['mean']:.1f}%")
    
    return {
        "fps": summary['fps'],
        "latency_ms": summary['latency'],
        "cpu_usage": summary['cpu'],
    }


def save_sample_images(camera, detector, depth_estimator, output_dir, num_samples=5):
    """Save sample detection and depth images."""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    print(f"\nSaving {num_samples} sample images...")
    
    for i in range(num_samples):
        ret, frame = camera.read()
        if not ret:
            continue
        
        # Detection
        boxes, scores, class_ids = detector.detect(frame)
        det_frame = frame.copy()
        for box in boxes:
            x1, y1, x2, y2 = box.astype(int)
            cv2.rectangle(det_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # Depth
        depth_map = depth_estimator.estimate(frame)
        depth_colored = depth_estimator.apply_colormap(depth_map, cv2.COLORMAP_INFERNO)
        
        # Save
        cv2.imwrite(str(output_path / f"sample_{i}_detection.jpg"), det_frame)
        cv2.imwrite(str(output_path / f"sample_{i}_depth.jpg"), depth_colored)
        
        print(f"  Saved sample {i + 1}/{num_samples}")


def create_demo_gif(camera, detector, output_path="docs/demo.gif", duration=10, fps=15):
    """Create demo GIF."""
    output_file = Path(output_path)
    output_file.parent.mkdir(exist_ok=True, parents=True)
    
    print(f"\nCreating demo GIF ({duration}s @ {fps}fps)...")
    
    frames = []
    num_frames = duration * fps
    
    for i in range(num_frames):
        ret, frame = camera.read()
        if not ret:
            continue
        
        # Detect
        boxes, scores, class_ids = detector.detect(frame)
        
        # Draw
        for box, score, class_id in zip(boxes, scores, class_ids):
            x1, y1, x2, y2 = box.astype(int)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            label = f"{detector.get_class_name(class_id)}: {score:.2f}"
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Resize for smaller GIF
        resized = cv2.resize(frame, (640, 360))
        frames.append(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))
        
        if (i + 1) % fps == 0:
            print(f"  Captured {i + 1}/{num_frames} frames...")
    
    # Save GIF
    import imageio
    imageio.mimsave(str(output_file), frames, duration=1.0/fps, loop=0)
    print(f"✓ Demo GIF saved to {output_file}")


def main():
    """Main benchmark entry point."""
    # Load config
    config = load_config("config.example.yaml")
    
    print("=" * 60)
    print("Edge HUD Jarvis - Benchmark Suite")
    print("=" * 60)
    
    # Check models
    yolo_path = Path(config.yolo.model_path)
    depth_path = Path(config.depth.model_path)
    
    if not yolo_path.exists():
        print(f"\n❌ YOLO11 model not found: {yolo_path}")
        print("Please run: python scripts/export_yolo11.py")
        return
    
    if not depth_path.exists():
        print(f"\n⚠ Depth model not found: {depth_path}")
        print("Skipping depth benchmark...")
        depth_enabled = False
    else:
        depth_enabled = True
    
    # Initialize models
    print(f"\nLoading models...")
    detector = YOLO11Detector(
        model_path=str(yolo_path),
        conf_threshold=config.yolo.conf_threshold,
        iou_threshold=config.yolo.iou_threshold,
    )
    
    if depth_enabled:
        depth_estimator = DepthAnythingV2(model_path=str(depth_path))
    else:
        depth_estimator = None
    
    # Initialize camera
    camera = Camera(
        camera_index=config.camera.index,
        width=config.camera.width,
        height=config.camera.height,
        fps=config.camera.fps,
        backend=config.camera.backend,
    )
    
    if not camera.is_opened:
        print("❌ Failed to open camera")
        return
    
    # Run benchmarks
    results = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "config": {
            "resolution": f"{config.camera.width}x{config.camera.height}",
            "warmup_frames": config.benchmark.warmup_frames,
            "test_frames": config.benchmark.test_frames,
        },
        "yolo11": {},
        "depth_anything_v2": {},
    }
    
    # YOLO11 benchmark
    results["yolo11"] = benchmark_yolo11(
        detector, camera, config, num_frames=config.benchmark.test_frames
    )
    
    # Depth benchmark
    if depth_enabled:
        results["depth_anything_v2"] = benchmark_depth(
            depth_estimator, camera, config, num_frames=config.benchmark.test_frames
        )
    
    # Save sample images
    if depth_enabled:
        save_sample_images(
            camera, detector, depth_estimator,
            config.evidence.output_dir,
            num_samples=config.evidence.num_sample_images
        )
    
    # Create demo GIF
    create_demo_gif(camera, detector)
    
    # Save results
    output_path = Path(config.benchmark.output_path)
    output_path.parent.mkdir(exist_ok=True, parents=True)
    
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print("\n" + "=" * 60)
    print("Benchmark Complete")
    print("=" * 60)
    print(f"Results saved to: {output_path}")
    
    # Cleanup
    camera.release()


if __name__ == "__main__":
    main()
