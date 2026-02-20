import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List
import base64
import cv2
import numpy as np

from database.manager import DatabaseManager
from core.recognition.face_recognizer_openvino import FaceRecognizer
from core.detection.face_detector import FaceDetector
from api.schemas import StudentCreate, StudentResponse

router = APIRouter()
db = DatabaseManager()
recognizer = FaceRecognizer()
face_detector = FaceDetector()

@router.get("/", response_model=List[StudentResponse])
async def get_all_students():
    """Get all students"""
    students = db.get_all_students()
    return [
        {
            "student_id": s.student_id,
            "university_id": s.university_id,
            "student_name": s.student_name,
            "email": s.email,
            "has_embedding": s.student_id in recognizer.embeddings_db
        }
        for s in students
    ]

@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(student_id: int):
    """Get student by ID"""
    student = db.get_student(student_id=student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    return {
        "student_id": student.student_id,
        "university_id": student.university_id,
        "student_name": student.student_name,
        "email": student.email,
        "has_embedding": student.student_id in recognizer.embeddings_db
    }

@router.post("/", response_model=StudentResponse)
async def create_student(student: StudentCreate):
    """Create new student"""
    try:
        student_id = db.add_student(
            university_id=student.university_id,
            name=student.student_name,
            email=student.email
        )
        
        created_student = db.get_student(student_id=student_id)
        return {
            "student_id": created_student.student_id,
            "university_id": created_student.university_id,
            "student_name": created_student.student_name,
            "email": created_student.email,
            "has_embedding": False
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{student_id}")
async def delete_student(student_id: int):
    """Delete student"""
    student = db.get_student(student_id=student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    db.delete_student(student_id)
    
    if student_id in recognizer.embeddings_db:
        recognizer.remove_person(student_id)
        recognizer.save_embeddings()
    
    return {"message": "Student deleted successfully"}

@router.post("/{student_id}/enroll")
async def enroll_face(student_id: int, image: UploadFile = File(...)):
    """Enroll student face from uploaded image"""
    student = db.get_student(student_id=student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Read image
    contents = await image.read()
    nparr = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid image")
    
    # Detect face
    faces = face_detector.detect(frame)
    if not faces:
        raise HTTPException(status_code=400, detail="No face detected in image")
    
    # Get face crop
    x1, y1, x2, y2 = faces[0]
    face_crop = frame[y1:y2, x1:x2]
    
    # Enroll
    success = recognizer.add_person(student_id, face_crop)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to extract embedding")
    
    recognizer.save_embeddings()
    
    return {
        "message": f"Successfully enrolled {student.student_name}",
        "student_id": student_id
    }

@router.get("/{student_id}/embedding-status")
async def get_embedding_status(student_id: int):
    """Check if student has face embedding"""
    student = db.get_student(student_id=student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    has_embedding = student_id in recognizer.embeddings_db
    
    return {
        "student_id": student_id,
        "university_id": student.university_id,
        "student_name": student.student_name,
        "has_embedding": has_embedding
    }