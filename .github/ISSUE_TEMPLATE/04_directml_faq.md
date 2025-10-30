name: Documentation - DirectML FAQ
about: Create comprehensive DirectML troubleshooting guide
title: "[DOCS] DirectML FAQ and Troubleshooting"
labels: documentation, help wanted
assignees: ''

---

## Description

Create a comprehensive FAQ document for DirectML setup, troubleshooting, and common issues on Windows.

## Sections to Include

### 1. Installation

**Q: How do I verify DirectML is working?**

```python
import onnxruntime as ort
print(ort.get_available_providers())
# Should include 'DmlExecutionProvider'
```

**Q: DirectML not in providers list?**

- Ensure Windows 10 1903+ or Windows 11
- Update GPU drivers (AMD/Intel/NVIDIA)
- Reinstall `onnxruntime-directml`

### 2. Performance

**Q: Why is DirectML slower than CUDA?**

- DirectML is cross-platform abstraction
- ~2-3x slower than native CUDA
- Still faster than CPU-only

**Q: How to improve DirectML performance?**

- Use FP16 precision
- Update GPU drivers
- Close background GPU apps
- Increase power mode (Windows)

### 3. Common Errors

**Q: `DML_E_INVALID_GRAPH` error?**

- Model not compatible with DirectML
- Try simplifying with `onnxsim`
- Check opset version (use opset 12-14)

**Q: Out of memory errors?**

- Reduce input resolution
- Lower batch size
- Close other apps

**Q: Slow first inference?**

- DirectML compiles kernels on first run
- Expect 5-10s warmup
- Subsequent runs are fast

### 4. Hardware-Specific

**AMD Ryzen iGPU:**
- Enable "iGPU Dedicated Memory" in BIOS
- Minimum 2GB VRAM recommended
- Use Adrenalin drivers 23.x+

**Intel Iris Xe:**
- Update to latest Intel Graphics drivers
- Enable "Resizable BAR" in BIOS

**NVIDIA (without CUDA):**
- DirectML works but CUDA is faster
- Use CUDA if available

### 5. Benchmarking

**Q: How to benchmark my GPU?**

```powershell
python scripts/bench.py
cat evidence/bench.json
```

**Q: Expected FPS on my hardware?**

See [Benchmarks](../docs/benchmarks.md) for reference.

### 6. Debugging

**Q: How to enable verbose logging?**

```python
import onnxruntime as ort
ort.set_default_logger_severity(0)  # Verbose
```

**Q: Model loads but inference fails?**

- Check input shape
- Verify data type (FP16 vs FP32)
- Try CPU provider for comparison

## Implementation

1. Create `docs/directml_faq.md`
2. Link from main README
3. Add to mkdocs navigation
4. Include Windows screenshots

## Acceptance Criteria

- [ ] All common issues covered
- [ ] Code examples tested
- [ ] Screenshots for Windows settings
- [ ] Linked from README
- [ ] Deployed to GitHub Pages

## Resources

- [DirectML Documentation](https://learn.microsoft.com/en-us/windows/ai/directml/)
- [ONNX Runtime DirectML](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html)

## Difficulty

⭐⭐ Easy-Medium - Requires documentation writing and testing.
