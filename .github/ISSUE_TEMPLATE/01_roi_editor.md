name: Good First Issue - ROI Polygon Editor
about: Add interactive ROI polygon editor to HUD
title: "[FEATURE] Interactive ROI Polygon Editor"
labels: good first issue, enhancement, ui
assignees: ''

---

## Description

Add an interactive polygon editor to the HUD overlay for defining Region of Interest (ROI) areas without editing YAML manually.

## Current Behavior

Users must manually edit `config.example.yaml` to define ROI polygons:

```yaml
roi:
  regions:
    - name: "door"
      polygon:
        - [100, 100]
        - [500, 100]
        - [500, 400]
        - [100, 400]
```

## Desired Behavior

- Press `R` key to enter ROI edit mode
- Click on frame to add polygon vertices
- Right-click to close polygon
- Save to config with name prompt
- Visual feedback (highlighted vertices, edges)

## Implementation Hints

1. Add key handler in `src/app/main.py` for `R` key
2. Store vertices in list during edit mode
3. Draw temporary polygon with OpenCV `cv2.polylines()`
4. On completion, update config and save YAML
5. Use `PySide6.QtWidgets.QInputDialog` for name input

## Files to Modify

- `src/app/main.py` (key handler)
- `src/core/config.py` (add save method)

## Acceptance Criteria

- [ ] Edit mode activated with `R` key
- [ ] Visual feedback for vertices
- [ ] Polygon saved to `config.example.yaml`
- [ ] No crashes on invalid polygon
- [ ] README updated with new feature

## Difficulty

⭐ Easy - Good first issue for contributors familiar with OpenCV and Qt.

## Resources

- [OpenCV Drawing Functions](https://docs.opencv.org/4.x/dc/da5/tutorial_py_drawing_functions.html)
- [PySide6 Input Dialogs](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QInputDialog.html)
