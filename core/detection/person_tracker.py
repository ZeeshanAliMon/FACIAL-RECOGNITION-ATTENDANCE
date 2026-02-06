# core/detection/person_tracker.py
from ultralytics import YOLO

class PersonTracker:
    def __init__(self, model_path='models/yolov8n.pt', conf=0.3):
        self.model = YOLO(model_path)
        self.conf = conf
    
    def track(self, frame):
        results = self.model.track(
            frame,
            persist=True,
            conf=self.conf,
            classes=[0],
            verbose=False
        )
        
        persons = []
        
        if results and results[0].boxes is not None and results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            ids = results[0].boxes.id.cpu().numpy()
            
            for box, tid in zip(boxes, ids):
                x1, y1, x2, y2 = map(int, box)
                persons.append((x1, y1, x2, y2, int(tid)))
        
        return persons