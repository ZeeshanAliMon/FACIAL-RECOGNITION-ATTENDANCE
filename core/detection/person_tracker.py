from ultralytics import YOLO

class PersonTracker:
    def __init__(self, model_path='models/yolov8n.pt', conf=0.3):
        self.model = YOLO(model_path)
        self.conf = conf
        
        self.model.overrides['imgsz'] = 480
    
    def track(self, frame):
        results = self.model(
            frame,
            conf=self.conf,
            classes=[0],
            verbose=False,
            imgsz=480
        )
        
        persons = []
        
        if results and results[0].boxes is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            
            for idx, box in enumerate(boxes):
                x1, y1, x2, y2 = map(int, box)
                persons.append((x1, y1, x2, y2, idx))
        
        return persons