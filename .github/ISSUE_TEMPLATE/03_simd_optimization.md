name: Performance - Refactor Decode with SIMD
about: Optimize YOLO decode and NMS with SIMD intrinsics
title: "[PERF] SIMD Optimizations for Decode/NMS"
labels: performance, optimization
assignees: ''

---

## Description

Refactor YOLO11 decode and NMS postprocessing to use SIMD (AVX2/SSE) intrinsics for faster CPU execution, targeting 20-30% speedup.

## Current Performance

- NMS: ~0.7ms (NumPy vectorized)
- Decode: ~2.5ms (Python loops)
- **Bottleneck:** Box coordinate conversion

## Proposed Optimizations

### 1. SIMD Decode (AVX2)

Use NumPy with explicit SIMD-friendly operations:

```python
# Current (slow)
for i in range(len(boxes)):
    x1 = cx[i] - w[i] / 2
    y1 = cy[i] - h[i] / 2
    # ...

# Optimized (SIMD-friendly)
x1 = cx - w * 0.5  # Vectorized
y1 = cy - h * 0.5
```

### 2. Numba JIT Compilation

```python
from numba import jit

@jit(nopython=True, parallel=True)
def decode_boxes(boxes_cxcywh):
    # ...
```

### 3. C++ Extension (Optional)

- Write decode/NMS in C++ with AVX2 intrinsics
- Build Python extension with pybind11
- Fallback to NumPy if not compiled

## Implementation Steps

1. **Benchmark baseline**
   ```python
   python scripts/bench_decode.py --baseline
   ```

2. **Refactor decode** with vectorized NumPy

3. **Add Numba JIT** (optional, requires `numba` package)

4. **Benchmark optimized**
   ```python
   python scripts/bench_decode.py --optimized
   ```

5. **Compare results** (target: >20% speedup)

## Acceptance Criteria

- [ ] Decode speedup >20%
- [ ] NMS speedup >15%
- [ ] No accuracy regression (IoU match 100%)
- [ ] Benchmark script included
- [ ] Works on Windows (AVX2) and Linux
- [ ] Fallback for non-AVX2 CPUs
- [ ] CI tests pass

## Files to Modify

- `src/cv/yolo11.py` (decode method)
- `scripts/bench_decode.py` (new benchmark)
- `requirements.txt` (add `numba` if used)

## Resources

- [NumPy SIMD Optimization](https://numpy.org/doc/stable/reference/simd/index.html)
- [Numba JIT Compilation](https://numba.pydata.org/)
- [pybind11 Tutorial](https://pybind11.readthedocs.io/)

## Difficulty

⭐⭐⭐⭐ Hard - Requires profiling and low-level optimization.
