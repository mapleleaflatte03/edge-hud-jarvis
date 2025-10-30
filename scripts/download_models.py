"""Download models if not present."""
import sys
from pathlib import Path
import urllib.request


def download_file(url: str, output_path: Path):
    """Download file with progress."""
    print(f"Downloading {output_path.name}...")
    
    def reporthook(blocknum, blocksize, totalsize):
        readsofar = blocknum * blocksize
        if totalsize > 0:
            percent = readsofar * 1e2 / totalsize
            s = f"\r{percent:5.1f}% {readsofar / (1024*1024):>8.1f} MB / {totalsize / (1024*1024):.1f} MB"
            sys.stderr.write(s)
            if readsofar >= totalsize:
                sys.stderr.write("\n")
        else:
            sys.stderr.write(f"\rRead {readsofar / (1024*1024):.1f} MB\n")
    
    urllib.request.urlretrieve(url, str(output_path), reporthook)
    print(f"✓ Downloaded {output_path}")


def main():
    """Download models."""
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    print("=" * 60)
    print("Model Download Script")
    print("=" * 60)
    
    # Note: These are placeholder URLs
    # For YOLO11, use scripts/export_yolo11.py instead
    # For Depth-Anything v2, download from official repo
    
    print("\nYOLO11n:")
    print("  Please run: python scripts/export_yolo11.py")
    
    print("\nDepth-Anything v2 Small:")
    print("  Please download from: https://github.com/DepthAnything/Depth-Anything-V2")
    print("  Or use the official ONNX export script")
    
    print("\nAlternatively, you can download pre-converted ONNX models from:")
    print("  - HuggingFace Model Hub")
    print("  - ONNX Model Zoo")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
