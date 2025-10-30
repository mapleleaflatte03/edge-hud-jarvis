"""ByteTrack multi-object tracker."""
import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import OrderedDict
from filterpy.kalman import KalmanFilter


class KalmanBoxTracker:
    """Kalman Filter for bounding box tracking."""
    
    count = 0
    
    def __init__(self, bbox: np.ndarray):
        """Initialize Kalman filter for bbox [x1, y1, x2, y2]."""
        self.kf = KalmanFilter(dim_x=7, dim_z=4)
        
        # State transition matrix
        self.kf.F = np.array([
            [1, 0, 0, 0, 1, 0, 0],
            [0, 1, 0, 0, 0, 1, 0],
            [0, 0, 1, 0, 0, 0, 1],
            [0, 0, 0, 1, 0, 0, 0],
            [0, 0, 0, 0, 1, 0, 0],
            [0, 0, 0, 0, 0, 1, 0],
            [0, 0, 0, 0, 0, 0, 1]
        ])
        
        # Measurement matrix
        self.kf.H = np.array([
            [1, 0, 0, 0, 0, 0, 0],
            [0, 1, 0, 0, 0, 0, 0],
            [0, 0, 1, 0, 0, 0, 0],
            [0, 0, 0, 1, 0, 0, 0]
        ])
        
        # Measurement noise
        self.kf.R[2:, 2:] *= 10.0
        
        # Process noise
        self.kf.P[4:, 4:] *= 1000.0
        self.kf.P *= 10.0
        self.kf.Q[-1, -1] *= 0.01
        self.kf.Q[4:, 4:] *= 0.01
        
        # Initialize state
        self.kf.x[:4] = self._convert_bbox_to_z(bbox)
        
        self.time_since_update = 0
        self.id = KalmanBoxTracker.count
        KalmanBoxTracker.count += 1
        self.history = []
        self.hits = 0
        self.hit_streak = 0
        self.age = 0
        
    def _convert_bbox_to_z(self, bbox: np.ndarray) -> np.ndarray:
        """Convert [x1, y1, x2, y2] to [x, y, s, r]."""
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        x = bbox[0] + w / 2.0
        y = bbox[1] + h / 2.0
        s = w * h
        r = w / float(h) if h != 0 else 1.0
        return np.array([x, y, s, r]).reshape((4, 1))
    
    def _convert_x_to_bbox(self, x: np.ndarray) -> np.ndarray:
        """Convert [x, y, s, r] to [x1, y1, x2, y2]."""
        w = np.sqrt(x[2] * x[3])
        h = x[2] / w if w != 0 else 0
        return np.array([
            x[0] - w / 2.0,
            x[1] - h / 2.0,
            x[0] + w / 2.0,
            x[1] + h / 2.0
        ]).flatten()
    
    def update(self, bbox: np.ndarray):
        """Update the state with observed bbox."""
        self.time_since_update = 0
        self.history = []
        self.hits += 1
        self.hit_streak += 1
        self.kf.update(self._convert_bbox_to_z(bbox))
    
    def predict(self) -> np.ndarray:
        """Advance state and return predicted bbox."""
        if (self.kf.x[6] + self.kf.x[2]) <= 0:
            self.kf.x[6] *= 0.0
        
        self.kf.predict()
        self.age += 1
        
        if self.time_since_update > 0:
            self.hit_streak = 0
        self.time_since_update += 1
        
        self.history.append(self._convert_x_to_bbox(self.kf.x))
        return self.history[-1]
    
    def get_state(self) -> np.ndarray:
        """Return current bbox estimate."""
        return self._convert_x_to_bbox(self.kf.x)


class ByteTracker:
    """ByteTrack multi-object tracker."""
    
    def __init__(
        self,
        track_thresh: float = 0.5,
        match_thresh: float = 0.8,
        track_buffer: int = 30,
        frame_rate: int = 30
    ):
        self.track_thresh = track_thresh
        self.match_thresh = match_thresh
        self.track_buffer = track_buffer
        self.frame_rate = frame_rate
        
        self.tracked_tracks: List[KalmanBoxTracker] = []
        self.lost_tracks: List[KalmanBoxTracker] = []
        self.removed_tracks: List[KalmanBoxTracker] = []
        
        self.frame_id = 0
        
    def update(
        self,
        boxes: np.ndarray,
        scores: np.ndarray,
        class_ids: np.ndarray
    ) -> List[Dict]:
        """Update tracker with new detections."""
        self.frame_id += 1
        
        if len(boxes) == 0:
            # No detections, just predict existing tracks
            for track in self.tracked_tracks:
                track.predict()
            
            return self._get_outputs()
        
        # Separate high and low score detections
        high_mask = scores >= self.track_thresh
        low_mask = scores < self.track_thresh
        
        high_boxes = boxes[high_mask]
        high_scores = scores[high_mask]
        high_class_ids = class_ids[high_mask]
        
        # Predict existing tracks
        for track in self.tracked_tracks:
            track.predict()
        
        # Match high score detections with existing tracks
        matched, unmatched_tracks, unmatched_dets = self._match(
            high_boxes, high_scores, self.tracked_tracks
        )
        
        # Update matched tracks
        for track_idx, det_idx in matched:
            self.tracked_tracks[track_idx].update(high_boxes[det_idx])
        
        # Handle unmatched tracks
        for track_idx in unmatched_tracks:
            track = self.tracked_tracks[track_idx]
            if track.time_since_update <= self.track_buffer:
                self.lost_tracks.append(track)
            else:
                self.removed_tracks.append(track)
        
        self.tracked_tracks = [
            self.tracked_tracks[i] for i in range(len(self.tracked_tracks))
            if i not in unmatched_tracks
        ]
        
        # Initialize new tracks for unmatched high score detections
        for det_idx in unmatched_dets:
            new_track = KalmanBoxTracker(high_boxes[det_idx])
            self.tracked_tracks.append(new_track)
        
        return self._get_outputs()
    
    def _match(
        self,
        detections: np.ndarray,
        scores: np.ndarray,
        tracks: List[KalmanBoxTracker]
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """Match detections to tracks using IoU."""
        if len(tracks) == 0:
            return [], [], list(range(len(detections)))
        
        if len(detections) == 0:
            return [], list(range(len(tracks))), []
        
        # Compute IoU matrix
        iou_matrix = self._compute_iou_matrix(detections, tracks)
        
        # Hungarian matching
        try:
            from lapx import lapjv
            matches, unmatched_dets, unmatched_tracks = self._lapjv_match(iou_matrix)
        except ImportError:
            # Fallback to greedy matching
            matches, unmatched_dets, unmatched_tracks = self._greedy_match(iou_matrix)
        
        return matches, unmatched_tracks, unmatched_dets
    
    def _compute_iou_matrix(
        self,
        detections: np.ndarray,
        tracks: List[KalmanBoxTracker]
    ) -> np.ndarray:
        """Compute IoU matrix between detections and tracks."""
        track_boxes = np.array([track.get_state() for track in tracks])
        
        # Compute IoU
        iou_matrix = np.zeros((len(tracks), len(detections)))
        
        for t, track_box in enumerate(track_boxes):
            for d, det_box in enumerate(detections):
                iou_matrix[t, d] = self._compute_iou(track_box, det_box)
        
        return iou_matrix
    
    def _compute_iou(self, box1: np.ndarray, box2: np.ndarray) -> float:
        """Compute IoU between two boxes."""
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        
        inter_area = max(0, x2 - x1) * max(0, y2 - y1)
        
        box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
        box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
        
        union_area = box1_area + box2_area - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area
    
    def _greedy_match(
        self,
        iou_matrix: np.ndarray
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """Greedy matching fallback."""
        matches = []
        matched_tracks = set()
        matched_dets = set()
        
        # Sort by IoU descending
        flat_indices = np.argsort(-iou_matrix.flatten())
        
        for idx in flat_indices:
            t = idx // iou_matrix.shape[1]
            d = idx % iou_matrix.shape[1]
            
            if t in matched_tracks or d in matched_dets:
                continue
            
            if iou_matrix[t, d] >= self.match_thresh:
                matches.append((t, d))
                matched_tracks.add(t)
                matched_dets.add(d)
        
        unmatched_tracks = [t for t in range(iou_matrix.shape[0]) if t not in matched_tracks]
        unmatched_dets = [d for d in range(iou_matrix.shape[1]) if d not in matched_dets]
        
        return matches, unmatched_dets, unmatched_tracks
    
    def _lapjv_match(
        self,
        iou_matrix: np.ndarray
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """Hungarian matching using lapjv."""
        from lapx import lapjv
        
        # Convert IoU to cost (1 - IoU)
        cost_matrix = 1 - iou_matrix
        
        # Solve assignment
        _, x, _ = lapjv(cost_matrix, extend_cost=True, cost_limit=1 - self.match_thresh)
        
        matches = []
        unmatched_dets = []
        
        for d, t in enumerate(x):
            if t >= 0 and t < len(iou_matrix):
                matches.append((t, d))
            else:
                unmatched_dets.append(d)
        
        matched_tracks = {m[0] for m in matches}
        unmatched_tracks = [t for t in range(len(iou_matrix)) if t not in matched_tracks]
        
        return matches, unmatched_dets, unmatched_tracks
    
    def _get_outputs(self) -> List[Dict]:
        """Get tracked objects as output."""
        outputs = []
        
        for track in self.tracked_tracks:
            if track.time_since_update <= 1:
                bbox = track.get_state()
                outputs.append({
                    "track_id": track.id,
                    "bbox": bbox,
                    "score": 1.0,  # Tracked objects are considered confident
                })
        
        return outputs
