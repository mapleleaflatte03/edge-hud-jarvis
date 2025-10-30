"""Auto-generate evidence pack for GitHub."""
import sys
import json
import hashlib
import platform
import subprocess
from pathlib import Path
from datetime import datetime
import zipfile
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import psutil
    import GPUtil
    from src.cv.yolo11 import YOLO11Detector
    from src.core.config import load_config
    from src.core.metrics import MetricsCollector
except ImportError as e:
    print(f"[ERROR] Missing dependency: {e}")
    sys.exit(1)


def get_sha256(filepath):
    """Calculate SHA256 hash."""
    sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def get_system_info():
    """Collect system information."""
    info = {
        "timestamp": datetime.now().isoformat(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
        },
        "cpu": {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "max_frequency_mhz": psutil.cpu_freq().max if psutil.cpu_freq() else 0,
        },
        "memory": {
            "total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        },
        "gpu": []
    }
    
    try:
        gpus = GPUtil.getGPUs()
        for gpu in gpus:
            info["gpu"].append({
                "name": gpu.name,
                "memory_mb": gpu.memoryTotal,
                "driver": gpu.driver,
            })
    except:
        info["gpu"] = [{"name": "N/A"}]
    
    return info


def benchmark_model(model_path, num_iterations=100):
    """Benchmark ONNX model."""
    print(f"\n[Benchmark] Testing {model_path}...")
    
    detector = YOLO11Detector(model_path=str(model_path))
    metrics = MetricsCollector()
    
    # Dummy frames
    dummy_frame = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
    
    # Warmup
    for _ in range(10):
        detector.detect(dummy_frame)
    
    # Benchmark
    import time
    for i in range(num_iterations):
        start = time.perf_counter()
        boxes, scores, class_ids = detector.detect(dummy_frame)
        end = time.perf_counter()
        
        inference_time = (end - start) * 1000
        metrics.record_frame(inference_time)
        
        if (i + 1) % 20 == 0:
            print(f"  Progress: {i+1}/{num_iterations} frames")
    
    results = {
        "model": model_path,
        "iterations": num_iterations,
        "fps": metrics.get_fps(),
        "latency_ms": {
            "avg": metrics.get_avg_latency(),
            "p50": metrics.get_percentile_latency(50),
            "p95": metrics.get_percentile_latency(95),
            "p99": metrics.get_percentile_latency(99),
        },
        "sha256": get_sha256(model_path),
        "file_size_mb": round(Path(model_path).stat().st_size / (1024**2), 2),
    }
    
    print(f"  FPS: {results['fps']:.2f}")
    print(f"  Latency (avg): {results['latency_ms']['avg']:.2f} ms")
    print(f"  Latency (p95): {results['latency_ms']['p95']:.2f} ms")
    
    return results


def capture_screenshots():
    """Capture screenshots from demo."""
    print("\n[Screenshots] Capturing demo screenshots...")
    
    screenshots_dir = Path("evidence/screenshots")
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("  [SKIP] No camera available")
        return []
    
    screenshots = []
    
    try:
        # Load detector
        model_path = "models/yolo11n_fp16_true.onnx"
        if not Path(model_path).exists():
            model_path = "models/yolo11n_fp16.onnx"
        
        detector = YOLO11Detector(model_path=str(model_path))
        
        # Capture 5 frames
        for i in range(5):
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Run detection
            boxes, scores, class_ids = detector.detect(frame)
            
            # Draw boxes
            for j, (box, score, cls_id) in enumerate(zip(boxes, scores, class_ids)):
                x1, y1, x2, y2 = box.astype(int)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                label = f"ID:{cls_id} {score:.2f}"
                cv2.putText(frame, label, (x1, y1-5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # Save
            filename = f"screenshot_{i+1}.jpg"
            filepath = screenshots_dir / filename
            cv2.imwrite(str(filepath), frame)
            screenshots.append(str(filepath))
            print(f"  Saved: {filename}")
            
            cv2.waitKey(500)
    
    finally:
        cap.release()
    
    return screenshots


def generate_readme(system_info, benchmark_results):
    """Generate evidence README."""
    readme = f"""# Edge HUD JARVIS - Evidence Pack

Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## System Information

- **OS**: {system_info['platform']['system']} {system_info['platform']['release']}
- **Processor**: {system_info['platform']['processor']}
- **CPU Cores**: {system_info['cpu']['physical_cores']} physical, {system_info['cpu']['logical_cores']} logical
- **RAM**: {system_info['memory']['total_gb']} GB
- **GPU**: {system_info['gpu'][0]['name']}
- **Python**: {system_info['python']['version']}

## Benchmark Results

"""
    
    for result in benchmark_results:
        readme += f"""### {Path(result['model']).name}

- **File Size**: {result['file_size_mb']} MB
- **SHA256**: `{result['sha256']}`
- **FPS**: {result['fps']:.2f}
- **Latency (Avg)**: {result['latency_ms']['avg']:.2f} ms
- **Latency (P95)**: {result['latency_ms']['p95']:.2f} ms
- **Latency (P99)**: {result['latency_ms']['p99']:.2f} ms

"""
    
    readme += """## Files Included

- `system_info.json` - Full system specifications
- `benchmark_results.json` - Detailed benchmark data
- `screenshots/` - Demo screenshots with detections
- `README.md` - This file

## Verification

All model files are verified with SHA256 hashes. To verify:

```bash
# Windows PowerShell
Get-FileHash models\\yolo11n_fp16_true.onnx -Algorithm SHA256

# Linux/Mac
sha256sum models/yolo11n_fp16_true.onnx
```

## Reproducibility

To reproduce these results:

```bash
# Setup
python -m venv venv
.\\venv\\Scripts\\activate  # Windows
pip install -r requirements.txt

# Benchmark
python benchmark_multi.py

# Run HUD
python hud_final.py
```

---
*Auto-generated by scripts/generate_evidence.py*
"""
    
    return readme


def main():
    print("=" * 70)
    print("  EVIDENCE PACK GENERATOR")
    print("=" * 70)
    
    evidence_dir = Path("evidence")
    evidence_dir.mkdir(exist_ok=True)
    
    # 1. System info
    print("\n[1/5] Collecting system info...")
    system_info = get_system_info()
    
    with open(evidence_dir / "system_info.json", "w") as f:
        json.dump(system_info, f, indent=2)
    print("  Saved: evidence/system_info.json")
    
    # 2. Benchmark models
    print("\n[2/5] Benchmarking models...")
    benchmark_results = []
    
    models = [
        "models/yolo11n_fp16_true.onnx",
        "models/yolo11n_fp16.onnx",
    ]
    
    for model_path in models:
        if Path(model_path).exists():
            try:
                result = benchmark_model(model_path, num_iterations=100)
                benchmark_results.append(result)
            except Exception as e:
                print(f"  [ERROR] {model_path}: {e}")
    
    with open(evidence_dir / "benchmark_results.json", "w") as f:
        json.dump(benchmark_results, f, indent=2)
    print("  Saved: evidence/benchmark_results.json")
    
    # 3. Screenshots
    print("\n[3/5] Capturing screenshots...")
    try:
        screenshots = capture_screenshots()
    except Exception as e:
        print(f"  [ERROR] Screenshot capture failed: {e}")
        screenshots = []
    
    # 4. Generate README
    print("\n[4/5] Generating README...")
    readme = generate_readme(system_info, benchmark_results)
    
    with open(evidence_dir / "README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print("  Saved: evidence/README.md")
    
    # 5. Create ZIP
    print("\n[5/5] Creating evidence.zip...")
    zip_path = Path("evidence.zip")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in evidence_dir.rglob("*"):
            if file.is_file():
                arcname = file.relative_to(evidence_dir.parent)
                zipf.write(file, arcname)
                print(f"  Added: {arcname}")
    
    print(f"\n[OK] Evidence pack created: {zip_path}")
    print(f"     Size: {zip_path.stat().st_size / (1024**2):.2f} MB")
    
    print("\n" + "=" * 70)
    print("  EVIDENCE GENERATION COMPLETE")
    print("=" * 70)
    print("\nNext steps:")
    print("  1. Review evidence/ folder")
    print("  2. Upload evidence.zip to GitHub release")
    print("  3. Commit & push all changes")
    print()


if __name__ == "__main__":
    main()
