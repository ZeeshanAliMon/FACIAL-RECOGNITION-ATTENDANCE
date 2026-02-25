import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List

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
    students = db.get_all_students()
    return [
        {
            "student_id": s.student_id,
            "university_id": s.university_id,
            "student_name": s.student_name,
            "email": s.email,
            "has_embedding": recognizer.has_person(s.university_id)
        }
        for s in students
    ]

@router.get("/{university_id}", response_model=StudentResponse)
async def get_student(university_id: str):
    student = db.get_student(university_id=university_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {
        "student_id": student.student_id,
        "university_id": student.university_id,
        "student_name": student.student_name,
        "email": student.email,
        "has_embedding": recognizer.has_person(university_id)
    }

@router.post("/", response_model=StudentResponse)
async def create_student(student: StudentCreate):
    try:
        student_id = db.add_student(
            university_id=student.university_id,
            name=student.student_name,
            email=student.email
        )
        created = db.get_student(student_id=student_id)
        return {
            "student_id": created.student_id,
            "university_id": created.university_id,
            "student_name": created.student_name,
            "email": created.email,
            "has_embedding": False
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{university_id}")
async def delete_student(university_id: str):
    student = db.get_student(university_id=university_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete_student(student.student_id)
    recognizer.remove_person(university_id)
    recognizer.save_embeddings()
    return {"message": "Student deleted successfully"}

@router.post("/{university_id}/enroll")
async def enroll_face(university_id: str, images: List[UploadFile] = File(...)):
    student = db.get_student(university_id=university_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    face_crops = []
    for image in images:
        contents = await image.read()
        nparr = np.frombuffer(contents, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            continue
        faces = face_detector.detect(frame)
        if not faces:
            continue
        x1, y1, x2, y2 = faces[0]
        face_crops.append(frame[y1:y2, x1:x2])

    if not face_crops:
        raise HTTPException(status_code=400, detail="No faces detected in any image")

    success = recognizer.add_person(university_id, face_crops)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to extract embeddings")

    recognizer.save_embeddings()
    return {
        "message": f"Successfully enrolled {student.student_name} with {len(face_crops)} images",
        "university_id": university_id,
        "images_used": len(face_crops)
    }

@router.get("/{university_id}/embedding-status")
async def get_embedding_status(university_id: str):
    student = db.get_student(university_id=university_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {
        "university_id": university_id,
        "student_name": student.student_name,
        "has_embedding": recognizer.has_person(university_id),
        "embedding_count": len(recognizer.embeddings_db.get(university_id, []))
    }