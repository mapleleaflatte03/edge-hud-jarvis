"""Video and GIF writer for saving clips."""
import cv2
import numpy as np
import imageio
from pathlib import Path
from typing import List, Optional
from collections import deque


class VideoWriter:
    """Write video clips to MP4 or GIF."""
    
    def __init__(
        self,
        max_duration: float = 15.0,
        fps: int = 30,
        output_dir: str = "data"
    ):
        self.max_duration = max_duration
        self.fps = fps
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
        self.max_frames = int(max_duration * fps)
        self.buffer: deque = deque(maxlen=self.max_frames)
        
    def add_frame(self, frame: np.ndarray):
        """Add frame to buffer."""
        self.buffer.append(frame.copy())
    
    def save_mp4(self, filename: str, frames: Optional[List[np.ndarray]] = None) -> str:
        """Save frames as MP4 video."""
        if frames is None:
            frames = list(self.buffer)
        
        if len(frames) == 0:
            print("No frames to save")
            return ""
        
        output_path = self.output_dir / filename
        
        # Get frame dimensions
        h, w = frames[0].shape[:2]
        
        # Create VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(str(output_path), fourcc, self.fps, (w, h))
        
        for frame in frames:
            writer.write(frame)
        
        writer.release()
        
        print(f"Saved {len(frames)} frames to {output_path}")
        return str(output_path)
    
    def save_gif(
        self,
        filename: str,
        frames: Optional[List[np.ndarray]] = None,
        duration: Optional[float] = None,
        downsample: int = 1
    ) -> str:
        """Save frames as GIF."""
        if frames is None:
            frames = list(self.buffer)
        
        if len(frames) == 0:
            print("No frames to save")
            return ""
        
        # Downsample frames if needed
        if downsample > 1:
            frames = frames[::downsample]
        
        output_path = self.output_dir / filename
        
        # Convert BGR to RGB
        rgb_frames = [cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) for frame in frames]
        
        # Calculate duration per frame
        if duration is None:
            duration = 1.0 / self.fps * downsample
        
        # Save as GIF
        imageio.mimsave(
            str(output_path),
            rgb_frames,
            duration=duration,
            loop=0
        )
        
        print(f"Saved {len(rgb_frames)} frames to {output_path}")
        return str(output_path)
    
    def save_recent_clip(self, filename: str, duration: float = 10.0, format: str = "mp4") -> str:
        """Save recent clip of specified duration."""
        num_frames = min(int(duration * self.fps), len(self.buffer))
        
        if num_frames == 0:
            print("No frames in buffer")
            return ""
        
        # Get most recent frames
        recent_frames = list(self.buffer)[-num_frames:]
        
        if format.lower() == "gif":
            return self.save_gif(filename, recent_frames, downsample=2)
        else:
            return self.save_mp4(filename, recent_frames)
    
    def clear_buffer(self):
        """Clear frame buffer."""
        self.buffer.clear()
    
    def get_buffer_duration(self) -> float:
        """Get current buffer duration in seconds."""
        return len(self.buffer) / self.fps if self.fps > 0 else 0.0
