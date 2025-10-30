# Architecture

## System Overview

Edge HUD Jarvis is designed as a modular, real-time computer vision pipeline optimized for DirectML on AMD Ryzen iGPUs.

## Pipeline Diagram

```mermaid
graph LR
    A[Camera Input] --> B[Preprocessor]
    B --> C[YOLO11 FP16]
    C --> D[NMS Decode CPU]
    D --> E[ByteTrack]
    E --> F[HUD Overlay]
    
    B --> G[Depth-Anything v2]
    G --> H[Colormap]
    H --> F
    
    F --> I[Display]
    
    style C fill:#4CAF50
    style G fill:#2196F3
    style F fill:#FF9800
```

## Component Architecture

### 1. Core Layer (`src/core`)

**Responsibilities:**
- Configuration management (YAML + Pydantic validation)
- Structured logging (JSON Lines with rotation)
- Metrics collection (FPS, p50/p95 latency, CPU/GPU usage)

**Key Classes:**
- `Config`: Type-safe configuration with defaults
- `MetricsCollector`: Real-time performance monitoring
- `setup_logger()`: JSON logging with 10MB rotation

### 2. Computer Vision Layer (`src/cv`)

#### YOLO11 Detector

```mermaid
graph TB
    A[Input Image HWC] --> B[Letterbox Resize 640x640]
    B --> C[Normalize 0-1]
    C --> D[Transpose to CHW]
    D --> E[ONNX Runtime DirectML]
    E --> F[Decode cx,cy,w,h]
    F --> G[NMS IoU=0.5]
    G --> H[Filter conf>0.25]
    H --> I[Output: boxes, scores, class_ids]
```

**Optimizations:**
- FP16 precision (2x speedup)
- Letterbox padding with 114 gray border
- CPU-based NMS (NumPy vectorized)
- Provider fallback: DirectML → CPU

#### ByteTrack

**Algorithm:**
1. Separate detections: high-score (>0.5) and low-score
2. Match high-score with existing tracks (IoU matching)
3. Initialize new tracks for unmatched high-score detections
4. Handle lost tracks (buffer=30 frames)

**Kalman Filter State:**
- State vector: `[x, y, s, r, vx, vy, vs]` (7D)
- Measurement: `[x, y, s, r]` (4D)
- Process noise: Conservative for appearance changes

#### Depth-Anything v2

**Pipeline:**
1. Resize to 518x518
2. ImageNet normalization
3. ONNX inference → depth map (1, 1, H, W)
4. Resize to original resolution
5. Normalize to [0, 1]
6. Apply colormap (inferno/viridis/jet)

### 3. I/O Layer (`src/io`)

#### Camera

**DirectShow Backend:**
- Retry logic (3 attempts)
- Auto-reconnect on frame loss
- Property validation

**Error Handling:**
- Graceful degradation on camera loss
- User notification via console

#### Video Writer

**Features:**
- Circular buffer (15s @ 30fps)
- MP4 export (MPEG-4 codec)
- GIF export with downsampling
- Recent clip capture (10s command)

### 4. Application Layer (`src/app`)

#### HUD Overlay (PySide6)

**Window Properties:**
- `Qt.WindowStaysOnTopHint`
- `Qt.FramelessWindowHint`
- `Qt.WA_TranslucentBackground`
- `Qt.WA_TransparentForMouseEvents` (click-through)

**Rendering:**
- FPS counter (top-left)
- Detection boxes with labels
- Track IDs
- ROI polygons (from config)
- CPU/GPU usage bar

**Keyboard Shortcuts:**
- `F8`: Toggle HUD visibility
- `Ctrl+Q`: Quit

## Data Flow

### Inference Loop

```python
while running:
    # 1. Capture
    frame = camera.read()
    
    # 2. Detect
    boxes, scores, class_ids = yolo.detect(frame)
    
    # 3. Track
    tracks = tracker.update(boxes, scores, class_ids)
    
    # 4. (Optional) Depth
    if depth_enabled:
        depth_map = depth.estimate(frame)
    
    # 5. Visualize
    hud.update(frame, tracks, depth_map)
    
    # 6. Metrics
    metrics.record_frame(latency_ms)
```

### Benchmark Flow

```python
# Warmup (50 frames)
for _ in range(50):
    detector.detect(dummy_frame)

# Collect metrics (200 frames)
latencies = []
for _ in range(200):
    start = time.perf_counter()
    detector.detect(frame)
    latencies.append(time.perf_counter() - start)

# Compute statistics
p50 = np.percentile(latencies, 50)
p95 = np.percentile(latencies, 95)
```

## Design Decisions

### Why ONNX Runtime?

- **DirectML support** (AMD/Intel/NVIDIA)
- **Graph optimization** (constant folding, operator fusion)
- **FP16 acceleration** (automatic on DirectML)
- **Cross-platform** (future Linux support)

### Why CPU NMS?

- **Deterministic** (GPU NMS has precision variance)
- **Simple** (no custom kernels)
- **Fast enough** (NumPy vectorized, <5ms for typical detections)

### Why Separate Modules?

- **Testability** (isolated unit tests)
- **Reusability** (swap YOLO for other detectors)
- **Maintainability** (clear boundaries)

## Performance Characteristics

### Bottlenecks

1. **YOLO11 inference** (~30ms @ 720p)
2. **Depth estimation** (~60ms @ 720p)
3. **Camera capture** (~10ms with DirectShow)

### Optimizations Applied

- [x] FP16 precision
- [x] Letterbox resize (minimize distortion)
- [x] NMS vectorization
- [x] DirectML provider
- [ ] Batch processing (future: batch=4 for offline)
- [ ] SIMD decode (future: AVX2 postprocessing)

## Error Handling Strategy

### Camera Failures

- Retry 3 times with 1s delay
- Fall back to video file
- User notification

### Model Load Failures

- Check file existence first
- Validate ONNX format
- Provider fallback (DirectML → CPU)
- Graceful exit with instructions

### Runtime Errors

- Log to JSON Lines
- Continue processing (skip frame)
- Metrics not affected

## Future Architecture

### v0.2 (Gesture Control)

```mermaid
graph LR
    A[Camera] --> B[Hand Detection]
    B --> C[Landmark Estimation]
    C --> D[Gesture Classifier]
    D --> E[Command Dispatcher]
    E --> F[HUD Actions]
```

### v0.3 (OCR)

```mermaid
graph LR
    A[ROI Crop] --> B[Text Detection]
    B --> C[Text Recognition]
    C --> D[Language Model]
    D --> E[Structured Output]
```

## Testing Strategy

### Unit Tests

- Model loading
- Forward pass with dummy input
- Output shape validation
- No timeout (<5s per test)

### Integration Tests

- Full pipeline (camera → detection → tracking → HUD)
- Benchmark validation
- Evidence pack generation

### CI Tests

- DirectML availability
- Smoke test (dummy inference)
- Pytest suite
- Artifact upload

## Deployment

### Standalone Executable

```bash
pyinstaller --onefile \
  --add-data "models:models" \
  --add-data "config.example.yaml:." \
  --hidden-import onnxruntime.capi.onnxruntime_pybind11_state \
  src/app/main.py
```

### Distribution

- GitHub Releases (binary + evidence pack)
- Portable (no installation)
- Config via YAML

---

**Next:** [Benchmarks](benchmarks.md)
