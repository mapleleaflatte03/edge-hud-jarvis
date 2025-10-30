"""System Verification Script - Kiểm tra toàn bộ hệ thống."""
import sys
from pathlib import Path

print("=" * 70)
print("  EDGE HUD JARVIS - SYSTEM VERIFICATION")
print("=" * 70)
print()

# 1. Python version
print("[1/8] Python Version:")
print(f"  ✅ {sys.version}")
print()

# 2. ONNX Runtime
print("[2/8] ONNX Runtime:")
try:
    import onnxruntime as ort
    providers = ort.get_available_providers()
    print(f"  ✅ Version: {ort.__version__}")
    print(f"  ✅ Providers: {', '.join(providers)}")
    if 'DmlExecutionProvider' in providers:
        print("  ✅ DirectML: AVAILABLE")
    else:
        print("  ⚠️ DirectML: NOT AVAILABLE (will use CPU)")
except Exception as e:
    print(f"  ❌ Error: {e}")
print()

# 3. Core dependencies
print("[3/8] Core Dependencies:")
deps = {
    'numpy': 'numpy',
    'opencv-python': 'cv2',
    'ultralytics': 'ultralytics',
    'PySide6': 'PySide6',
    'psutil': 'psutil',
    'GPUtil': 'GPUtil',
}

for name, module in deps.items():
    try:
        mod = __import__(module)
        version = getattr(mod, '__version__', 'unknown')
        print(f"  ✅ {name}: {version}")
    except ImportError:
        print(f"  ❌ {name}: NOT INSTALLED")
print()

# 4. Voice dependencies
print("[4/8] Voice Control:")
try:
    import faster_whisper
    print(f"  ✅ faster-whisper: {faster_whisper.__version__}")
except ImportError:
    print("  ⚠️ faster-whisper: NOT INSTALLED (voice control disabled)")

try:
    import sounddevice
    print(f"  ✅ sounddevice: {sounddevice.__version__}")
except ImportError:
    print("  ⚠️ sounddevice: NOT INSTALLED")
print()

# 5. Models
print("[5/8] ONNX Models:")
models = [
    "models/yolo11n_fp16_true.onnx",
    "models/yolo11n_fp16.onnx",
    "models/yolo11n.onnx",
]

for model in models:
    path = Path(model)
    if path.exists():
        size_mb = path.stat().st_size / (1024**2)
        print(f"  ✅ {path.name}: {size_mb:.2f} MB")
    else:
        print(f"  ❌ {path.name}: NOT FOUND")
print()

# 6. Config
print("[6/8] Configuration:")
config_path = Path("config.example.yaml")
if config_path.exists():
    print(f"  ✅ config.example.yaml: EXISTS")
else:
    print(f"  ❌ config.example.yaml: NOT FOUND")
print()

# 7. Camera test
print("[7/8] Camera Test:")
try:
    import cv2
    cap = cv2.VideoCapture(0)
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            h, w = frame.shape[:2]
            print(f"  ✅ Camera 0: OK ({w}x{h})")
        else:
            print("  ⚠️ Camera 0: Opened but cannot read frames")
        cap.release()
    else:
        print("  ❌ Camera 0: Cannot open")
except Exception as e:
    print(f"  ❌ Camera error: {e}")
print()

# 8. GPU info
print("[8/8] GPU Information:")
try:
    import GPUtil
    gpus = GPUtil.getGPUs()
    if gpus:
        for gpu in gpus:
            print(f"  ✅ {gpu.name}")
            print(f"     Memory: {gpu.memoryTotal} MB")
            print(f"     Driver: {gpu.driver}")
    else:
        print("  ⚠️ No GPU detected (integrated GPU may not be visible)")
except:
    print("  ⚠️ GPUtil not available")

try:
    import platform
    print(f"  💻 CPU: {platform.processor()}")
except:
    pass
print()

print("=" * 70)
print("  VERIFICATION COMPLETE")
print("=" * 70)
print()

# Summary
print("🎯 RECOMMENDATIONS:")
print()

has_directml = False
try:
    import onnxruntime as ort
    has_directml = 'DmlExecutionProvider' in ort.get_available_providers()
except:
    pass

if has_directml:
    print("  ✅ DirectML enabled - Expect 30+ FPS on GPU")
else:
    print("  ⚠️ DirectML disabled - Expect 10-15 FPS on CPU")
    print("     To enable: pip install onnxruntime-directml")

has_fp16_true = Path("models/yolo11n_fp16_true.onnx").exists()
if has_fp16_true:
    print("  ✅ FP16 true model available - Best performance")
else:
    print("  ⚠️ FP16 true model missing")
    print("     Run: python scripts/convert_fp16.py")

print()
print("📦 TO RUN:")
print("  python hud_final.py")
print()
