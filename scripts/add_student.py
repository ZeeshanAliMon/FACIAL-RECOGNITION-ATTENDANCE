import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import glob
from database.manager import DatabaseManager
from core.recognition.face_recognizer_openvino import FaceRecognizer
from core.detection.face_detector import FaceDetector

def add_student_from_dataset(dataset_path='Dataset'):
    db = DatabaseManager()
    recognizer = FaceRecognizer()
    face_detector = FaceDetector()
    
    student_folders = [f for f in os.listdir(dataset_path) if os.path.isdir(os.path.join(dataset_path, f))]
    
    for folder_name in student_folders:
        folder_path = os.path.join(dataset_path, folder_name)
        image_files = glob.glob(os.path.join(folder_path, '*.*'))
        
        if not image_files:
            print(f"⚠ No images in {folder_name}, skipping")
            continue
        
        print(f"\n Processing {folder_name}...")
        
        embeddings = []
        valid_images = 0
        
        for img_path in image_files:
            img = cv2.imread(img_path)
            if img is None:
                continue
            
            faces = face_detector.detect(img)
            if not faces:
                continue
            
            x1, y1, x2, y2 = faces[0]
            face_crop = img[y1:y2, x1:x2]
            
            if face_crop.size == 0:
                continue
            
            embedding = recognizer.get_embedding(face_crop)
            embeddings.append(embedding)
            valid_images += 1
        
        if valid_images == 0:
            print(f"✗ No valid faces found for {folder_name}")
            continue
        
        import numpy as np
        avg_embedding = np.mean(embeddings, axis=0)
        
        student = db.get_student(university_id=folder_name)
        if not student:
            student_id = db.add_student(
                university_id=folder_name,
                name=folder_name.replace('_', ' ').title(),
                email=f"{folder_name.lower()}@university.edu"
            )
        else:
            student_id = student.student_id
        
        recognizer.embeddings_db[student_id] = avg_embedding
        
        print(f"✓ Added {folder_name} with {valid_images} images (student_id: {student_id})")
    
    recognizer.save_embeddings()
    print(f"\n✓ Saved embeddings to {recognizer.db_path}")
    print(f"✓ Total students: {len(recognizer.embeddings_db)}")

def add_single_student():
    db = DatabaseManager()
    recognizer = FaceRecognizer()
    face_detector = FaceDetector()
    
    print("\n=== Add New Student ===")
    university_id = input("University ID: ")
    name = input("Student Name: ")
    email = input("Email (optional): ")
    
    student_id = db.add_student(university_id, name, email if email else None)
    print(f"✓ Student added (ID: {student_id})")
    
    print("\nCapture face images (press 's' to save, 'q' to quit)")
    
    cap = cv2.VideoCapture(0)
    images_captured = 0
    embeddings = []
    
    while images_captured < 10:
        ret, frame = cap.read()
        if not ret:
            break
        
        faces = face_detector.detect(frame)
        
        for x1, y1, x2, y2 in faces:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        cv2.putText(frame, f"Images: {images_captured}/10", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, "Press 's' to save, 'q' to quit", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        cv2.imshow("Capture Face", frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('s') and faces:
            x1, y1, x2, y2 = faces[0]
            face_crop = frame[y1:y2, x1:x2]
            
            embedding = recognizer.get_embedding(face_crop)
            embeddings.append(embedding)
            images_captured += 1
            print(f"✓ Captured image {images_captured}")
            
        elif key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    
    if embeddings:
        import numpy as np
        avg_embedding = np.mean(embeddings, axis=0)
        recognizer.embeddings_db[student_id] = avg_embedding
        recognizer.save_embeddings()
        print(f"\n✓ Added {name} with {len(embeddings)} images")
    else:
        print("\n✗ No images captured")

if __name__ == "__main__":
    print("1. Add students from Dataset folder")
    print("2. Add single student with webcam")
    choice = input("Choose option (1/2): ")
    
    if choice == '1':
        add_student_from_dataset()
    elif choice == '2':
        add_single_student()
    else:
        print("Invalid choice")