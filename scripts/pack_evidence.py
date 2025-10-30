"""Pack evidence for reproducibility."""
import sys
import json
import hashlib
import platform
import subprocess
from pathlib import Path
from datetime import datetime
import shutil

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import load_config


def get_file_sha256(filepath: Path) -> str:
    """Calculate SHA256 hash of a file."""
    sha256_hash = hashlib.sha256()
    
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    
    return sha256_hash.hexdigest()


def get_system_info() -> dict:
    """Collect system information."""
    info = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "platform": platform.platform(),
        "processor": platform.processor(),
        "python_version": platform.python_version(),
        "system": {
            "os": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
        },
    }
    
    # Try to get GPU info (Windows)
    try:
        result = subprocess.run(
            ["wmic", "path", "win32_VideoController", "get", "name"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                info["gpu"] = lines[1].strip()
    except:
        info["gpu"] = "Unknown"
    
    # Get ONNX Runtime version
    try:
        import onnxruntime as ort
        info["onnxruntime_version"] = ort.__version__
        info["onnxruntime_providers"] = ort.get_available_providers()
    except:
        info["onnxruntime_version"] = "Unknown"
    
    # Get package versions
    packages = [
        "numpy", "opencv-python", "ultralytics", "pyyaml",
        "pydantic", "psutil", "imageio", "PySide6"
    ]
    
    info["packages"] = {}
    for pkg in packages:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "show", pkg],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if line.startswith("Version:"):
                        info["packages"][pkg] = line.split(":", 1)[1].strip()
                        break
        except:
            pass
    
    return info


def create_system_md(output_dir: Path, system_info: dict, file_hashes: dict):
    """Create SYSTEM.md with system info and file hashes."""
    content = f"""# System Information

**Generated:** {system_info['timestamp']}

## Hardware

- **Platform:** {system_info['platform']}
- **Processor:** {system_info['processor']}
- **GPU:** {system_info.get('gpu', 'Unknown')}

## Software

- **OS:** {system_info['system']['os']} {system_info['system']['release']}
- **Python:** {system_info['python_version']}
- **ONNX Runtime:** {system_info.get('onnxruntime_version', 'Unknown')}
- **Available Providers:** {', '.join(system_info.get('onnxruntime_providers', []))}

## Package Versions

"""
    
    for pkg, version in system_info.get('packages', {}).items():
        content += f"- **{pkg}:** {version}\n"
    
    content += "\n## Model File Hashes (SHA256)\n\n"
    
    for file, hash_value in file_hashes.items():
        content += f"- `{file}`: `{hash_value}`\n"
    
    output_file = output_dir / "SYSTEM.md"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✓ Created {output_file}")


def create_what_why_verify_md(output_dir: Path):
    """Create WHAT-WHY-VERIFY.md documentation."""
    content = """# Edge HUD Jarvis - Evidence Pack

## WHAT is this?

This evidence pack contains:

1. **Benchmark results** (`bench.json`) - Performance metrics from actual hardware
2. **Sample images** - Visual proof of detection and depth estimation
3. **System information** (`SYSTEM.md`) - Hardware, software, and model details
4. **Verification guide** (this file) - How to reproduce these results

## WHY does it exist?

To provide **reproducible evidence** that:

- The models run on AMD Ryzen iGPU using DirectML
- Performance is measured objectively (FPS, latency p50/p95)
- The system works without CUDA/NVIDIA GPU
- Results can be verified by anyone with similar hardware

## HOW to VERIFY

### Prerequisites

1. Windows 10/11 with AMD GPU (Ryzen iGPU or discrete)
2. Python 3.11+
3. Git

### Reproduction Steps

```powershell
# 1. Clone repository
git clone https://github.com/<your-username>/edge-hud-jarvis.git
cd edge-hud-jarvis

# 2. Create virtual environment
python -m venv venv
.\\venv\\Scripts\\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Export YOLO11 model
python scripts/export_yolo11.py

# 5. Run benchmark
python scripts/bench.py
```

### Expected Results

Compare your `evidence/bench.json` with the provided one:

- **FPS@720p:** Should be within ±20% (hardware variance)
- **Latency p95:** Should be within ±30% (system load variance)
- **DirectML Provider:** Should appear in ONNX Runtime providers

### Verification Checklist

- [ ] Models load without errors
- [ ] DirectML provider is active (check console output)
- [ ] FPS > 10 @ 720p
- [ ] No CUDA/GPU errors
- [ ] Sample images show correct detections
- [ ] Benchmark completes successfully

## Support

If verification fails:

1. Check `SYSTEM.md` - compare with your hardware
2. Check `logs/app.jsonl` - look for errors
3. Open GitHub issue with your system info

---

**Generated by:** `scripts/pack_evidence.py`
"""
    
    output_file = output_dir / "WHAT-WHY-VERIFY.md"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✓ Created {output_file}")


def main():
    """Pack evidence."""
    config = load_config("config.example.yaml")
    
    print("=" * 60)
    print("Packing Evidence")
    print("=" * 60)
    
    evidence_dir = Path(config.evidence.output_dir)
    evidence_dir.mkdir(exist_ok=True, parents=True)
    
    # Collect system info
    print("\n[1/4] Collecting system information...")
    system_info = get_system_info()
    
    # Calculate file hashes
    print("[2/4] Calculating model file hashes...")
    file_hashes = {}
    
    model_files = [
        Path(config.yolo.model_path),
        Path(config.depth.model_path),
    ]
    
    for model_file in model_files:
        if model_file.exists():
            file_hashes[model_file.name] = get_file_sha256(model_file)
            print(f"  ✓ {model_file.name}: {file_hashes[model_file.name][:16]}...")
        else:
            print(f"  ⚠ {model_file.name}: Not found")
    
    # Copy benchmark results
    print("[3/4] Copying benchmark results...")
    bench_file = Path(config.benchmark.output_path)
    if bench_file.exists():
        shutil.copy(bench_file, evidence_dir / "bench.json")
        print(f"  ✓ Copied bench.json")
    else:
        print(f"  ⚠ bench.json not found, run scripts/bench.py first")
    
    # Create documentation
    print("[4/4] Creating documentation...")
    create_system_md(evidence_dir, system_info, file_hashes)
    create_what_why_verify_md(evidence_dir)
    
    # List evidence contents
    print("\n" + "=" * 60)
    print("Evidence Pack Contents")
    print("=" * 60)
    
    for item in sorted(evidence_dir.iterdir()):
        size = item.stat().st_size
        size_kb = size / 1024
        print(f"  {item.name:<30} {size_kb:>10.2f} KB")
    
    print("\n" + "=" * 60)
    print(f"Evidence pack ready in: {evidence_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
