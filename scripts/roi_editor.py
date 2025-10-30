"""Interactive ROI Polygon Editor."""
import cv2
import numpy as np
import json
from pathlib import Path


class ROIEditor:
    """Interactive polygon editor."""
    
    def __init__(self, video_source=0, width=1280, height=720):
        self.cap = cv2.VideoCapture(video_source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        self.polygons = []
        self.current_polygon = []
        self.drawing = False
        
        self.window_name = "ROI Editor"
        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self.mouse_callback)
        
        print("\n" + "=" * 70)
        print("  ROI POLYGON EDITOR")
        print("=" * 70)
        print("\nControls:")
        print("  LEFT CLICK   - Add point to polygon")
        print("  RIGHT CLICK  - Close current polygon")
        print("  C            - Clear all polygons")
        print("  S            - Save polygons to config.yaml")
        print("  Q / ESC      - Quit")
        print("\nTips:")
        print("  - Click points clockwise or counter-clockwise")
        print("  - Right-click to finish polygon")
        print("  - Create multiple polygons if needed")
        print("=" * 70)
        print()
    
    def mouse_callback(self, event, x, y, flags, param):
        """Handle mouse events."""
        if event == cv2.EVENT_LBUTTONDOWN:
            # Add point
            self.current_polygon.append([x, y])
            print(f"  Point {len(self.current_polygon)}: ({x}, {y})")
            
        elif event == cv2.EVENT_RBUTTONDOWN:
            # Close polygon
            if len(self.current_polygon) >= 3:
                self.polygons.append(self.current_polygon.copy())
                print(f"  [OK] Polygon {len(self.polygons)} closed with {len(self.current_polygon)} points")
                self.current_polygon = []
            else:
                print("  [WARN] Need at least 3 points to close polygon")
    
    def run(self):
        """Main loop."""
        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("[ERROR] Failed to read frame")
                break
            
            # Draw completed polygons
            for i, polygon in enumerate(self.polygons):
                pts = np.array(polygon, dtype=np.int32)
                
                # Fill with semi-transparent overlay
                overlay = frame.copy()
                cv2.fillPoly(overlay, [pts], (0, 255, 0))
                cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
                
                # Draw outline
                cv2.polylines(frame, [pts], True, (0, 255, 0), 2)
                
                # Label
                cx = int(np.mean([p[0] for p in polygon]))
                cy = int(np.mean([p[1] for p in polygon]))
                cv2.putText(frame, f"ROI {i+1}", (cx-30, cy),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Draw current polygon in progress
            if len(self.current_polygon) > 0:
                for i, point in enumerate(self.current_polygon):
                    cv2.circle(frame, tuple(point), 5, (0, 0, 255), -1)
                    if i > 0:
                        cv2.line(frame, tuple(self.current_polygon[i-1]),
                                tuple(point), (0, 0, 255), 2)
                
                # Show preview line to first point
                if len(self.current_polygon) >= 3:
                    cv2.line(frame, tuple(self.current_polygon[-1]),
                            tuple(self.current_polygon[0]), (255, 0, 0), 1)
            
            # Info overlay
            info_text = [
                f"Polygons: {len(self.polygons)}",
                f"Current points: {len(self.current_polygon)}",
                "RIGHT-CLICK to close | C-Clear | S-Save | Q-Quit"
            ]
            
            y_offset = 30
            for text in info_text:
                cv2.putText(frame, text, (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(frame, text, (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
                y_offset += 30
            
            cv2.imshow(self.window_name, frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q') or key == 27:  # Q or ESC
                break
            elif key == ord('c'):  # Clear
                self.polygons = []
                self.current_polygon = []
                print("  [OK] All polygons cleared")
            elif key == ord('s'):  # Save
                self.save_config()
        
        self.cap.release()
        cv2.destroyAllWindows()
    
    def save_config(self):
        """Save polygons to config."""
        if len(self.polygons) == 0:
            print("  [WARN] No polygons to save")
            return
        
        config_path = Path("config.yaml")
        
        # Read existing config
        if config_path.exists():
            with open(config_path, 'r') as f:
                lines = f.readlines()
        else:
            print(f"  [ERROR] {config_path} not found")
            return
        
        # Find ROI section
        roi_start = -1
        roi_end = -1
        
        for i, line in enumerate(lines):
            if line.strip().startswith('roi:'):
                roi_start = i
            elif roi_start >= 0 and line.strip() and not line.startswith(' ') and not line.startswith('\t'):
                roi_end = i
                break
        
        if roi_start < 0:
            print("  [ERROR] 'roi:' section not found in config.yaml")
            return
        
        if roi_end < 0:
            roi_end = len(lines)
        
        # Generate new ROI config
        new_roi_lines = [
            "roi:\n",
            "  enabled: true\n",
            "  regions:\n"
        ]
        
        for i, polygon in enumerate(self.polygons):
            new_roi_lines.append(f"    - name: roi_{i+1}\n")
            new_roi_lines.append("      polygon:\n")
            for point in polygon:
                new_roi_lines.append(f"        - [{point[0]}, {point[1]}]\n")
        
        # Replace ROI section
        new_lines = lines[:roi_start] + new_roi_lines + lines[roi_end:]
        
        # Backup
        backup_path = config_path.with_suffix('.yaml.bak')
        with open(backup_path, 'w') as f:
            f.writelines(lines)
        
        # Save
        with open(config_path, 'w') as f:
            f.writelines(new_lines)
        
        print(f"\n  [OK] Saved {len(self.polygons)} polygons to {config_path}")
        print(f"       Backup: {backup_path}")
        
        # Also save JSON
        json_path = Path("roi_config.json")
        roi_data = {
            "width": self.width,
            "height": self.height,
            "polygons": self.polygons
        }
        
        with open(json_path, 'w') as f:
            json.dump(roi_data, f, indent=2)
        
        print(f"       JSON: {json_path}")


def main():
    editor = ROIEditor()
    editor.run()


if __name__ == "__main__":
    main()
