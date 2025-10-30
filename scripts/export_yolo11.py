"""Export YOLO11n model to ONNX format with FP16 precision."""
import sys
from pathlib import Path

try:
    from ultralytics import YOLO
    import onnx
    from onnxsim import simplify
except ImportError as e:
    print(f"Missing required package: {e}")
    print("Please install: pip install ultralytics onnx onnxsim")
    sys.exit(1)


def export_yolo11n(output_dir: str = "models"):
    """Export YOLO11n to ONNX with FP16 and simplify."""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    print("=" * 60)
    print("Exporting YOLO11n to ONNX with FP16 precision")
    print("=" * 60)
    
    # Load YOLO11n model (will download if not cached)
    print("\n[1/3] Loading YOLO11n model...")
    model = YOLO("yolo11n.pt")
    
    # Export to ONNX
    print("\n[2/3] Exporting to ONNX format...")
    onnx_path = model.export(
        format="onnx",
        imgsz=640,
        half=True,  # FP16
        simplify=False,  # We'll simplify separately for better control
        opset=12,
    )
    
    print(f"✓ Exported to: {onnx_path}")
    
    # Simplify ONNX model
    print("\n[3/3] Simplifying ONNX model...")
    try:
        model_onnx = onnx.load(onnx_path)
        model_simplified, check = simplify(model_onnx)
        
        if check:
            output_file = output_path / "yolo11n_fp16.onnx"
            onnx.save(model_simplified, str(output_file))
            print(f"✓ Simplified model saved to: {output_file}")
            
            # Print model info
            input_shape = model_simplified.graph.input[0].type.tensor_type.shape
            print(f"\nModel Info:")
            print(f"  Input name: {model_simplified.graph.input[0].name}")
            print(f"  Input shape: [batch, {input_shape.dim[1].dim_value}, {input_shape.dim[2].dim_value}, {input_shape.dim[3].dim_value}]")
            print(f"  Outputs: {len(model_simplified.graph.output)}")
            
            for i, output in enumerate(model_simplified.graph.output):
                print(f"    Output {i}: {output.name}")
            
        else:
            print("⚠ Simplification failed, using original ONNX")
            
    except Exception as e:
        print(f"⚠ Simplification error: {e}")
        print("Using original ONNX export")
    
    print("\n" + "=" * 60)
    print("Export completed successfully!")
    print("=" * 60)
    print(f"\nNext steps:")
    print(f"  1. Verify model: python scripts/infer_yolo11_directml.py")
    print(f"  2. Run benchmark: python scripts/bench.py")


if __name__ == "__main__":
    export_yolo11n()
