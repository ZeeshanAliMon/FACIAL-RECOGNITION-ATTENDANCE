# test_detection_quick.py
import cv2
import os , sys
from core.detection.person_tracker import PersonTracker
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

tracker = PersonTracker(conf=0.3)  
cap = cv2.VideoCapture("video3.mp4")  

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    persons = tracker.track(frame)
    print(f"Detected {len(persons)} persons")  # Debug print
    
    for x1, y1, x2, y2, tid in persons:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, f"ID:{tid}", (x1, y1-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    
    cv2.imshow("Test", frame)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()