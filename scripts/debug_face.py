# scripts/debug_face.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
from core.camera.camera_manager import CameraManager
from core.detection.person_tracker import PersonTracker
from core.detection.face_detector import FaceDetector

camera_manager = CameraManager()
person_tracker = PersonTracker()
face_detector = FaceDetector(conf=0.1)  # Lower threshold

print("Testing face detection... Press ESC to quit")

while True:
    frame = camera_manager.capture_frame(classroom_id=1)
    
    if frame is None:
        break
    
    # Test 1: Face detection on full frame
    faces_full = face_detector.detect(frame)
    print(f"Faces in full frame: {len(faces_full)}")
    
    for x1, y1, x2, y2 in faces_full:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
    
    # Test 2: Person detection then face
    persons = person_tracker.track(frame)
    print(f"Persons detected: {len(persons)}")
    
    for x1, y1, x2, y2, tid in persons:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
        
        person_crop = frame[y1:y2, x1:x2]
        print(f"Person crop size: {person_crop.shape}")
        
        faces = face_detector.detect(person_crop)
        print(f"Faces in person crop: {len(faces)}")
    
    cv2.imshow("Debug", frame)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cv2.destroyAllWindows()