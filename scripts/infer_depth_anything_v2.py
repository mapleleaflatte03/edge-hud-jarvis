"""Depth-Anything v2 inference script."""
import sys
import cv2
import numpy as np
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cv.depth_anything import DepthAnythingV2
from src.io.camera import Camera
from src.core.config import load_config
from src.core.logger import setup_logger


def main():
    """Main depth estimation loop."""
    # Load config
    config = load_config("config.example.yaml")
    logger = setup_logger(log_dir=config.logging.log_dir, level=config.logging.level)
    
    logger.info("Starting Depth-Anything v2 inference")
    
    # Check if model exists
    model_path = Path(config.depth.model_path)
    if not model_path.exists():
        logger.error(f"Depth model not found: {model_path}")
        print(f"\n❌ Depth model not found: {model_path}")
        print(f"\nPlease download the model or update config.example.yaml")
        return
    
    # Initialize depth estimator
    print(f"\nLoading Depth-Anything v2 from {model_path}...")
    depth_estimator = DepthAnythingV2(model_path=str(model_path))
    
    # Get colormap
    colormap_dict = {
        "inferno": cv2.COLORMAP_INFERNO,
        "viridis": cv2.COLORMAP_VIRIDIS,
        "jet": cv2.COLORMAP_JET,
        "hot": cv2.COLORMAP_HOT,
    }
    colormap = colormap_dict.get(config.depth.colormap, cv2.COLORMAP_INFERNO)
    
    # Initialize camera
    print(f"Opening camera {config.camera.index}...")
    camera = Camera(
        camera_index=config.camera.index,
        width=config.camera.width,
        height=config.camera.height,
        fps=config.camera.fps,
        backend=config.camera.backend,
    )
    
    if not camera.is_opened:
        logger.error("Failed to open camera")
        print("❌ Failed to open camera")
        return
    
    print("\n" + "=" * 60)
    print("Press 'q' to quit")
    print("=" * 60 + "\n")
    
    fps_buffer = []
    
    try:
        while True:
            start_time = time.perf_counter()
            
            # Read frame
            ret, frame = camera.read()
            if not ret:
                logger.warning("Failed to read frame")
                continue
            
            # Estimate depth
            depth_map = depth_estimator.estimate(frame)
            
            # Apply colormap
            depth_colored = depth_estimator.apply_colormap(depth_map, colormap)
            
            # Blend with original
            blended = depth_estimator.blend_with_image(
                frame, depth_colored, alpha=config.depth.blend_alpha
            )
            
            # Calculate FPS
            end_time = time.perf_counter()
            fps = 1.0 / (end_time - start_time)
            fps_buffer.append(fps)
            if len(fps_buffer) > 30:
                fps_buffer.pop(0)
            avg_fps = np.mean(fps_buffer)
            
            # Draw FPS
            cv2.putText(blended, f"FPS: {avg_fps:.1f}", (20, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Show results
            cv2.imshow("Depth Map (Colored)", depth_colored)
            cv2.imshow("Blended", blended)
            
            # Handle keyboard
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        camera.release()
        cv2.destroyAllWindows()
        logger.info("Depth estimation stopped")


if __name__ == "__main__":
    main()
