import cv2
import numpy as np

class ZoomController:
    def __init__(self, zoom_levels=[1.0, 1.5]):
        self.zoom_levels = zoom_levels
    
    def apply_zoom(self, frame, zoom_level):
        if zoom_level == 1.0:
            return frame
        
        h, w = frame.shape[:2]
        new_h, new_w = int(h / zoom_level), int(w / zoom_level)
        
        center_y, center_x = h // 2, w // 2
        start_y = center_y - new_h // 2
        start_x = center_x - new_w // 2
        
        cropped = frame[start_y:start_y+new_h, start_x:start_x+new_w]
        zoomed = cv2.resize(cropped, (w, h))
        
        return zoomed
    
    def capture_with_zoom(self, camera, num_frames=2):
        frames = []
        
        for zoom in self.zoom_levels:
            for _ in range(num_frames):
                frame = camera.read()
                if frame is not None:
                    zoomed = self.apply_zoom(frame, zoom)
                    frames.append((zoomed, zoom))
        
        return frames