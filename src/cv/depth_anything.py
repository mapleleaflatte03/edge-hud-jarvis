"""Depth-Anything v2 depth estimation with ONNX Runtime DirectML."""
import cv2
import numpy as np
import onnxruntime as ort
from typing import List, Tuple, Optional
from pathlib import Path


class DepthAnythingV2:
    """Depth-Anything v2 monocular depth estimation."""
    
    def __init__(
        self,
        model_path: str,
        input_size: Tuple[int, int] = (518, 518),
        providers: Optional[List[str]] = None,
    ):
        self.model_path = Path(model_path)
        self.input_size = input_size
        
        # Setup providers
        if providers is None:
            providers = self._get_available_providers()
        
        print(f"Depth model using providers: {providers}")
        
        # Create session
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        try:
            self.session = ort.InferenceSession(
                str(self.model_path),
                sess_options,
                providers=providers
            )
            print(f"Depth model loaded: {self.model_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load depth model {self.model_path}: {e}")
        
        # Get input/output names
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        
    def _get_available_providers(self) -> List[str]:
        """Get available execution providers."""
        available = ort.get_available_providers()
        providers = []
        
        if "DmlExecutionProvider" in available:
            providers.append("DmlExecutionProvider")
        
        providers.append("CPUExecutionProvider")
        return providers
    
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """Preprocess image for depth estimation."""
        # Resize to model input size
        resized = cv2.resize(image, self.input_size, interpolation=cv2.INTER_LINEAR)
        
        # Convert to RGB and normalize
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        normalized = rgb.astype(np.float32) / 255.0
        
        # ImageNet normalization
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        normalized = (normalized - mean) / std
        
        # Transpose to CHW and add batch dimension
        input_tensor = np.transpose(normalized, (2, 0, 1))
        input_tensor = np.expand_dims(input_tensor, axis=0)
        
        return input_tensor
    
    def postprocess(self, depth_map: np.ndarray, orig_shape: Tuple[int, int]) -> np.ndarray:
        """Postprocess depth map to original image size."""
        # Remove batch and channel dimensions if present
        if depth_map.ndim == 4:
            depth_map = depth_map[0, 0]
        elif depth_map.ndim == 3:
            depth_map = depth_map[0]
        
        # Resize to original size
        depth_resized = cv2.resize(depth_map, (orig_shape[1], orig_shape[0]), interpolation=cv2.INTER_LINEAR)
        
        # Normalize to 0-1
        depth_min = depth_resized.min()
        depth_max = depth_resized.max()
        if depth_max > depth_min:
            depth_normalized = (depth_resized - depth_min) / (depth_max - depth_min)
        else:
            depth_normalized = depth_resized
        
        return depth_normalized
    
    def estimate(self, image: np.ndarray) -> np.ndarray:
        """Estimate depth map for an image."""
        orig_h, orig_w = image.shape[:2]
        
        # Preprocess
        input_tensor = self.preprocess(image)
        
        # Inference
        depth_map = self.session.run([self.output_name], {self.input_name: input_tensor})[0]
        
        # Postprocess
        depth_normalized = self.postprocess(depth_map, (orig_h, orig_w))
        
        return depth_normalized
    
    def apply_colormap(
        self,
        depth_map: np.ndarray,
        colormap: int = cv2.COLORMAP_INFERNO
    ) -> np.ndarray:
        """Apply colormap to depth map."""
        # Convert to uint8
        depth_uint8 = (depth_map * 255).astype(np.uint8)
        
        # Apply colormap
        colored = cv2.applyColorMap(depth_uint8, colormap)
        
        return colored
    
    def blend_with_image(
        self,
        image: np.ndarray,
        depth_colored: np.ndarray,
        alpha: float = 0.4
    ) -> np.ndarray:
        """Blend depth map with original image."""
        return cv2.addWeighted(image, 1 - alpha, depth_colored, alpha, 0)
