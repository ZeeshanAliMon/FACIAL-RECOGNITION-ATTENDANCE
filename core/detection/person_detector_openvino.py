import cv2
import numpy as np
from openvino.runtime import Core
from collections import defaultdict

class PersonDetectorOpenVINO:
    def __init__(self, model_path="models/person-detection-0202.xml", conf=0.5):
        self.conf = conf
        
        core = Core()
        model = core.read_model(model_path)
        self.compiled = core.compile_model(model, "CPU")
        
        self.input_layer = self.compiled.input(0)
        self.output_layer = self.compiled.output(0)
        
        self.input_shape = self.input_layer.shape
        
        self.next_id = 0
        self.tracks = {}
        self.max_disappeared = 5
        
        print(f"[INFO] OpenVINO Person Detector loaded")
        print(f"[INFO] Input shape: {self.input_shape}")
    
    def preprocess(self, frame):
        h, w = frame.shape[:2]
        
        n, c, input_h, input_w = self.input_shape
        
        resized = cv2.resize(frame, (input_w, input_h))
        
        blob = resized.transpose(2, 0, 1)
        blob = blob[np.newaxis, :]
        
        return blob, (w, h)
    
    def detect(self, frame):
        blob, (orig_w, orig_h) = self.preprocess(frame)
        
        detections = self.compiled([blob])[self.output_layer]
        
        persons = []
        
        for det in detections[0][0]:
            confidence = det[2]
            
            if confidence > self.conf:
                x1 = int(det[3] * orig_w)
                y1 = int(det[4] * orig_h)
                x2 = int(det[5] * orig_w)
                y2 = int(det[6] * orig_h)
                
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(orig_w, x2), min(orig_h, y2)
                
                bbox_area = (x2 - x1) * (y2 - y1)
                if bbox_area < 1000:
                    continue
                
                persons.append([x1, y1, x2, y2, confidence])
        
        return persons
    
    def track(self, frame):
        detections = self.detect(frame)
        
        if len(detections) == 0:
            for track_id in list(self.tracks.keys()):
                self.tracks[track_id]['disappeared'] += 1
                if self.tracks[track_id]['disappeared'] > self.max_disappeared:
                    del self.tracks[track_id]
            return []
        
        current_centers = []
        for det in detections:
            x1, y1, x2, y2, conf = det
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            current_centers.append((cx, cy, x1, y1, x2, y2, conf))
        
        if len(self.tracks) == 0:
            for cx, cy, x1, y1, x2, y2, conf in current_centers:
                self.tracks[self.next_id] = {
                    'bbox': (x1, y1, x2, y2),
                    'center': (cx, cy),
                    'disappeared': 0
                }
                self.next_id += 1
        else:
            track_ids = list(self.tracks.keys())
            track_centers = [self.tracks[tid]['center'] for tid in track_ids]
            
            D = np.zeros((len(track_centers), len(current_centers)))
            for i, (tx, ty) in enumerate(track_centers):
                for j, (cx, cy, *_) in enumerate(current_centers):
                    D[i, j] = np.sqrt((tx - cx)**2 + (ty - cy)**2)
            
            rows = D.min(axis=1).argsort()
            cols = D.argmin(axis=1)[rows]
            
            used_rows = set()
            used_cols = set()
            
            for row, col in zip(rows, cols):
                if row in used_rows or col in used_cols:
                    continue
                
                if D[row, col] > 100:
                    continue
                
                track_id = track_ids[row]
                cx, cy, x1, y1, x2, y2, conf = current_centers[col]
                
                self.tracks[track_id]['bbox'] = (x1, y1, x2, y2)
                self.tracks[track_id]['center'] = (cx, cy)
                self.tracks[track_id]['disappeared'] = 0
                
                used_rows.add(row)
                used_cols.add(col)
            
            unused_rows = set(range(len(track_centers))) - used_rows
            for row in unused_rows:
                track_id = track_ids[row]
                self.tracks[track_id]['disappeared'] += 1
                
                if self.tracks[track_id]['disappeared'] > self.max_disappeared:
                    del self.tracks[track_id]
            
            unused_cols = set(range(len(current_centers))) - used_cols
            for col in unused_cols:
                cx, cy, x1, y1, x2, y2, conf = current_centers[col]
                self.tracks[self.next_id] = {
                    'bbox': (x1, y1, x2, y2),
                    'center': (cx, cy),
                    'disappeared': 0
                }
                self.next_id += 1
        
        tracked_persons = []
        for track_id, track_data in self.tracks.items():
            x1, y1, x2, y2 = track_data['bbox']
            tracked_persons.append((x1, y1, x2, y2, track_id))
        
        return tracked_persons