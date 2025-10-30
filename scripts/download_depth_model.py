"""Download Depth-Anything v2 model from Hugging Face."""
import sys
from pathlib import Path

try:
    from huggingface_hub import hf_hub_download
except ImportError:
    print("❌ huggingface_hub not installed")
    print("Run: pip install huggingface_hub")
    sys.exit(1)

def download_depth_model():
    """Download Depth-Anything v2 Small ONNX model."""
    print("=" * 60)
    print("Downloading Depth-Anything V2 Small")
    print("=" * 60)
    
    output_dir = Path("models")
    output_dir.mkdir(exist_ok=True, parents=True)
    
    # Depth-Anything v2 repo info
    # Note: Cần tìm repo ONNX chính xác, có thể không có sẵn
    # Thử các options:
    repos = [
        ("depth-anything/Depth-Anything-V2-Small", "depth_anything_v2_vits.onnx"),
        ("LiheYoung/Depth-Anything", "checkpoints/depth_anything_vits14.pth"),
    ]
    
    print("\n🔍 Searching for Depth-Anything v2 model...")
    print("Note: ONNX version may not be available on HF")
    print("      You may need to convert from PyTorch")
    
    # For now, just show instructions
    print("\n" + "=" * 60)
    print("DEPTH MODEL DOWNLOAD INSTRUCTIONS")
    print("=" * 60)
    print("""
Depth-Anything v2 chưa có ONNX format chính thức trên Hugging Face.

Option 1: Convert from PyTorch (Recommended)
----------------------------------------------
1. Download PyTorch model:
   git clone https://github.com/DepthAnything/Depth-Anything-V2
   cd Depth-Anything-V2
   
2. Export to ONNX:
   python export_onnx.py --encoder vits --load-from checkpoints/depth_anything_v2_vits.pth

3. Copy model:
   cp depth_anything_v2_vits.onnx ../models/

Option 2: Use Pre-converted (If available)
-------------------------------------------
Check these sources:
- https://github.com/fabio-sim/Depth-Anything-ONNX
- https://huggingface.co/spaces (search for "depth anything onnx")

Option 3: Skip Depth for Now
-----------------------------
Focus on YOLO11 optimization first.
Depth can be added later.

Current implementation in src/cv/depth_anything.py supports:
- Input: 518x518
- Output: Depth map [H, W]
- Normalization: ImageNet mean/std
""")
    
    print("=" * 60)
    print("For this demo, we'll skip depth model download")
    print("YOLO11 detection + tracking is sufficient for testing")
    print("=" * 60)

if __name__ == "__main__":
    download_depth_model()
