"""Camera capture using OpenCV with DirectShow backend."""
import cv2
import numpy as np
from typing import Optional, Tuple
import time


class Camera:
    """Camera capture with retry logic."""
    
    def __init__(
        self,
        camera_index: int = 0,
        width: int = 1280,
        height: int = 720,
        fps: int = 30,
        backend: str = "DSHOW",
        max_retries: int = 3
    ):
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.fps = fps
        self.backend = backend
        self.max_retries = max_retries
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_opened = False
        
        self._open_camera()
    
    def _get_backend_flag(self) -> int:
        """Get OpenCV backend flag."""
        backend_map = {
            "DSHOW": cv2.CAP_DSHOW,
            "MSMF": cv2.CAP_MSMF,
            "ANY": cv2.CAP_ANY,
        }
        return backend_map.get(self.backend.upper(), cv2.CAP_DSHOW)
    
    def _open_camera(self) -> bool:
        """Open camera with retries."""
        backend_flag = self._get_backend_flag()
        
        for attempt in range(self.max_retries):
            try:
                self.cap = cv2.VideoCapture(self.camera_index, backend_flag)
                
                if not self.cap.isOpened():
                    print(f"Attempt {attempt + 1}/{self.max_retries}: Failed to open camera")
                    time.sleep(1)
                    continue
                
                # Set properties
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                self.cap.set(cv2.CAP_PROP_FPS, self.fps)
                
                # Verify settings
                actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                actual_fps = int(self.cap.get(cv2.CAP_PROP_FPS))
                
                print(f"Camera opened: {actual_width}x{actual_height} @ {actual_fps}fps")
                
                self.is_opened = True
                return True
                
            except Exception as e:
                print(f"Attempt {attempt + 1}/{self.max_retries}: Error opening camera: {e}")
                time.sleep(1)
        
        print("Failed to open camera after all retries")
        self.is_opened = False
        return False
    
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Read a frame from camera."""
        if not self.is_opened or self.cap is None:
            return False, None
        
        ret, frame = self.cap.read()
        
        if not ret:
            # Try to reopen camera
            print("Lost camera connection, attempting to reconnect...")
            self.release()
            if self._open_camera():
                ret, frame = self.cap.read()
            else:
                return False, None
        
        return ret, frame
    
    def release(self):
        """Release camera resources."""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.is_opened = False
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.release()
    
    def get_properties(self) -> dict:
        """Get current camera properties."""
        if not self.is_opened or self.cap is None:
            return {}
        
        return {
            "width": int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "fps": int(self.cap.get(cv2.CAP_PROP_FPS)),
            "backend": self.backend,
        }
