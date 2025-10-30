"""YOLO11 detector with ONNX Runtime DirectML backend."""
import cv2
import numpy as np
import onnxruntime as ort
from typing import List, Tuple, Optional
from pathlib import Path


class YOLO11Detector:
    """YOLO11 object detector using ONNX Runtime with DirectML."""
    
    def __init__(
        self,
        model_path: str,
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.5,
        input_size: int = 640,
        providers: Optional[List[str]] = None,
    ):
        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.input_size = input_size
        
        # Setup providers (DirectML first, CPU as fallback)
        if providers is None:
            providers = self._get_available_providers()
        
        print(f"Using providers: {providers}")
        
        # Create session
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        try:
            self.session = ort.InferenceSession(
                str(self.model_path),
                sess_options,
                providers=providers
            )
            print(f"Model loaded: {self.model_path}")
            print(f"Active provider: {self.session.get_providers()}")
        except Exception as e:
            raise RuntimeError(f"Failed to load model {self.model_path}: {e}")
        
        # Get input/output names
        self.input_name = self.session.get_inputs()[0].name
        self.output_names = [output.name for output in self.session.get_outputs()]
        
        # COCO class names (80 classes)
        self.class_names = self._get_coco_names()
        
    def _get_available_providers(self) -> List[str]:
        """Get available execution providers."""
        available = ort.get_available_providers()
        providers = []
        
        if "DmlExecutionProvider" in available:
            providers.append("DmlExecutionProvider")
            print("✓ DirectML available")
        else:
            print("⚠ DirectML not available, falling back to CPU")
        
        providers.append("CPUExecutionProvider")
        return providers
    
    def _get_coco_names(self) -> List[str]:
        """Get COCO class names."""
        return [
            'person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat',
            'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench', 'bird', 'cat',
            'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'backpack',
            'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee', 'skis', 'snowboard', 'sports ball',
            'kite', 'baseball bat', 'baseball glove', 'skateboard', 'surfboard', 'tennis racket',
            'bottle', 'wine glass', 'cup', 'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple',
            'sandwich', 'orange', 'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake', 'chair',
            'couch', 'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse',
            'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink', 'refrigerator',
            'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier', 'toothbrush'
        ]
    
    def preprocess(self, image: np.ndarray) -> Tuple[np.ndarray, float, Tuple[int, int]]:
        """Preprocess image with letterbox resize."""
        h, w = image.shape[:2]
        scale = min(self.input_size / h, self.input_size / w)
        new_h, new_w = int(h * scale), int(w * scale)
        
        # Resize
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        
        # Letterbox (pad to square)
        top = (self.input_size - new_h) // 2
        bottom = self.input_size - new_h - top
        left = (self.input_size - new_w) // 2
        right = self.input_size - new_w - left
        
        padded = cv2.copyMakeBorder(
            resized, top, bottom, left, right,
            cv2.BORDER_CONSTANT, value=(114, 114, 114)
        )
        
        # Convert to RGB and normalize
        rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
        normalized = rgb.astype(np.float32) / 255.0
        
        # Transpose to CHW and add batch dimension
        input_tensor = np.transpose(normalized, (2, 0, 1))  # HWC -> CHW
        input_tensor = np.expand_dims(input_tensor, axis=0)  # NCHW
        
        return input_tensor, scale, (left, top)
    
    def postprocess(
        self,
        outputs: np.ndarray,
        scale: float,
        padding: Tuple[int, int],
        orig_shape: Tuple[int, int]
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Decode YOLO outputs and apply NMS."""
        # outputs shape: (1, num_boxes, 84) for YOLO11 format
        # First 4 are bbox (cx, cy, w, h), rest are class scores
        
        predictions = outputs[0]  # Remove batch dimension
        
        # Filter by confidence
        max_scores = np.max(predictions[:, 4:], axis=1)
        mask = max_scores > self.conf_threshold
        filtered = predictions[mask]
        
        if len(filtered) == 0:
            return np.array([]), np.array([]), np.array([])
        
        # Extract boxes and scores
        boxes_cxcywh = filtered[:, :4]
        scores = np.max(filtered[:, 4:], axis=1)
        class_ids = np.argmax(filtered[:, 4:], axis=1)
        
        # Convert from center format to corner format
        boxes = np.zeros_like(boxes_cxcywh)
        boxes[:, 0] = boxes_cxcywh[:, 0] - boxes_cxcywh[:, 2] / 2  # x1
        boxes[:, 1] = boxes_cxcywh[:, 1] - boxes_cxcywh[:, 3] / 2  # y1
        boxes[:, 2] = boxes_cxcywh[:, 0] + boxes_cxcywh[:, 2] / 2  # x2
        boxes[:, 3] = boxes_cxcywh[:, 1] + boxes_cxcywh[:, 3] / 2  # y2
        
        # Scale back to original image
        boxes[:, [0, 2]] -= padding[0]
        boxes[:, [1, 3]] -= padding[1]
        boxes /= scale
        
        # Clip to image boundaries
        boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0, orig_shape[1])
        boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0, orig_shape[0])
        
        # Apply NMS
        indices = self.nms(boxes, scores, self.iou_threshold)
        
        return boxes[indices], scores[indices], class_ids[indices]
    
    def nms(self, boxes: np.ndarray, scores: np.ndarray, iou_threshold: float) -> np.ndarray:
        """Non-Maximum Suppression."""
        if len(boxes) == 0:
            return np.array([], dtype=int)
        
        x1 = boxes[:, 0]
        y1 = boxes[:, 1]
        x2 = boxes[:, 2]
        y2 = boxes[:, 3]
        
        areas = (x2 - x1) * (y2 - y1)
        order = scores.argsort()[::-1]
        
        keep = []
        while order.size > 0:
            i = order[0]
            keep.append(i)
            
            xx1 = np.maximum(x1[i], x1[order[1:]])
            yy1 = np.maximum(y1[i], y1[order[1:]])
            xx2 = np.minimum(x2[i], x2[order[1:]])
            yy2 = np.minimum(y2[i], y2[order[1:]])
            
            w = np.maximum(0.0, xx2 - xx1)
            h = np.maximum(0.0, yy2 - yy1)
            inter = w * h
            
            iou = inter / (areas[i] + areas[order[1:]] - inter)
            
            inds = np.where(iou <= iou_threshold)[0]
            order = order[inds + 1]
        
        return np.array(keep, dtype=int)
    
    def detect(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Run detection on an image."""
        orig_h, orig_w = image.shape[:2]
        
        # Preprocess
        input_tensor, scale, padding = self.preprocess(image)
        
        # Inference
        outputs = self.session.run(self.output_names, {self.input_name: input_tensor})
        
        # Postprocess
        boxes, scores, class_ids = self.postprocess(
            outputs[0], scale, padding, (orig_h, orig_w)
        )
        
        return boxes, scores, class_ids
    
    def get_class_name(self, class_id: int) -> str:
        """Get class name from class ID."""
        if 0 <= class_id < len(self.class_names):
            return self.class_names[class_id]
        return f"class_{class_id}"
