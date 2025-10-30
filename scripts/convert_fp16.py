"""Convert ONNX model to true FP16."""
import sys
from pathlib import Path
import onnx
from onnxconverter_common import float16

def convert_to_fp16(input_path, output_path):
    """Convert ONNX model to FP16."""
    print("=" * 60)
    print("ONNX Model FP16 Conversion")
    print("=" * 60)
    
    input_file = Path(input_path)
    output_file = Path(output_path)
    
    if not input_file.exists():
        print(f"❌ Input model not found: {input_file}")
        return False
    
    print(f"\n📥 Loading model: {input_file}")
    print(f"   Size: {input_file.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Load model
    model = onnx.load(str(input_file))
    
    print("\n🔄 Converting to FP16...")
    # Convert to FP16
    model_fp16 = float16.convert_float_to_float16(
        model,
        keep_io_types=True,  # Keep input/output as FP32 for compatibility
        disable_shape_infer=False
    )
    
    # Save
    output_file.parent.mkdir(exist_ok=True, parents=True)
    onnx.save(model_fp16, str(output_file))
    
    print(f"\n✅ Conversion complete!")
    print(f"📤 Output: {output_file}")
    print(f"   Size: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Calculate compression
    original_size = input_file.stat().st_size / 1024 / 1024
    new_size = output_file.stat().st_size / 1024 / 1024
    reduction = (1 - new_size / original_size) * 100
    
    print(f"\n📊 Compression: {reduction:.1f}% reduction")
    print(f"   {original_size:.2f} MB → {new_size:.2f} MB")
    
    return True

if __name__ == "__main__":
    input_model = "yolo11n.onnx"  # Original from Ultralytics (in root)
    output_model = "models/yolo11n_fp16_true.onnx"
    
    success = convert_to_fp16(input_model, output_model)
    
    if success:
        print("\n" + "=" * 60)
        print("Next step: Test inference with FP16 model")
        print("=" * 60)
        sys.exit(0)
    else:
        sys.exit(1)
