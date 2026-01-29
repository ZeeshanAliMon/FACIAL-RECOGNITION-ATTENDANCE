# scripts/test_webcam.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
from core.camera.camera_manager import CameraManager
from core.detection.person_tracker import PersonTracker
from core.detection.face_detector import FaceDetector
from core.recognition.face_recognizer_openvino import FaceRecognizer

camera_manager = CameraManager()
person_tracker = PersonTracker()
face_detector = FaceDetector()
recognizer = FaceRecognizer()

print("Opening webcam... Press ESC to quit")

while True:
    frame = camera_manager.capture_frame(classroom_id=1)
    
    if frame is None:
        print("No frame!")
        break
    
    persons = person_tracker.track(frame)
    
    for x1, y1, x2, y2, tid in persons:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        person_crop = frame[y1:y2, x1:x2]
        faces = face_detector.detect(person_crop)
        
        if faces:
            print("face")
            fx1, fy1, fx2, fy2 = faces[0]
            face_crop = person_crop[fy1:fy2, fx1:fx2]
            
            student_id, conf = recognizer.recognize(face_crop)
            name = f"ID:{student_id}" if student_id else "Unknown"
            
            cv2.putText(frame, name, (x1, y1-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            print("no face")
    
    cv2.imshow("Test", frame)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cv2.destroyAllWindows()