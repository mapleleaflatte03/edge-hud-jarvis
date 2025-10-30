name: Feature - Gesture Control (v0.2)
about: Add hand gesture recognition for HUD control
title: "[v0.2] Hand Gesture Control"
labels: enhancement, v0.2, gesture
assignees: ''

---

## Description

Implement hand gesture recognition for touchless HUD control, enabling commands like:

- ✋ **Palm up:** Pause detection
- 👍 **Thumbs up:** Resume detection
- ✌️ **Peace sign:** Save clip
- 👆 **Point up:** Toggle ROI

## Architecture

```mermaid
graph LR
    A[Camera Frame] --> B[Hand Detection]
    B --> C[Landmark Estimation]
    C --> D[Gesture Classifier]
    D --> E[Command Dispatcher]
    E --> F[HUD Action]
```

## Implementation Plan

### 1. Hand Detection

**Model:** MediaPipe Hands (ONNX export)

```python
# scripts/export_mediapipe_hands.py
from mediapipe import solutions
model = solutions.hands.Hands()
# Export to ONNX...
```

### 2. Landmark Estimation

**Input:** Hand bounding box  
**Output:** 21 keypoints (x, y, z)

### 3. Gesture Classifier

**Approach:** Rule-based or lightweight MLP

```python
def classify_gesture(landmarks):
    thumb_up = landmarks[4][1] < landmarks[3][1]
    fingers_extended = count_extended_fingers(landmarks)
    
    if thumb_up and fingers_extended == 1:
        return "thumbs_up"
    # ...
```

### 4. Command Dispatcher

```python
class GestureController:
    def __init__(self):
        self.gesture_queue = queue.Queue()
        
    def process_gesture(self, gesture: str):
        if gesture == "thumbs_up":
            self.enable_detection()
        elif gesture == "peace":
            self.save_clip()
```

### 5. Config Integration

```yaml
gesture:
  enabled: true
  model_path: "models/hand_landmark.onnx"
  confidence: 0.7
  gestures:
    - name: "thumbs_up"
      action: "resume_detection"
    - name: "peace"
      action: "save_clip"
```

## Dependencies

```
mediapipe>=0.10.0
# Or use ONNX-exported models
```

## Files to Create

- `src/cv/hand_detector.py`
- `src/cv/gesture_classifier.py`
- `src/app/gesture_controller.py`
- `scripts/export_mediapipe_hands.py`
- `tests/test_gesture.py`

## Acceptance Criteria

- [ ] Hand detection works in real-time (>15 FPS)
- [ ] Gesture recognition accuracy >90%
- [ ] 5 gestures supported
- [ ] Config toggle for gesture control
- [ ] No false positives in static scenes
- [ ] README and docs updated
- [ ] Demo GIF with gesture control

## Performance Target

- Hand detection: <15ms
- Gesture classification: <2ms
- Total overhead: <20ms (acceptable)

## Resources

- [MediaPipe Hands](https://google.github.io/mediapipe/solutions/hands.html)
- [Hand Gesture Recognition Tutorial](https://www.youtube.com/watch?v=NZde8Xt78Iw)
- [ONNX MediaPipe Export](https://github.com/PINTO0309/PINTO_model_zoo)

## Milestones

- [ ] v0.2.0-alpha: Hand detection only
- [ ] v0.2.0-beta: Basic gesture classification
- [ ] v0.2.0: Full gesture control with 5 gestures

## Difficulty

⭐⭐⭐⭐ Hard - Requires model export, pipeline integration, and UX design.

## Notes

- Prioritize FPS over accuracy
- Use separate thread for gesture processing
- Debounce gestures (500ms cooldown)
