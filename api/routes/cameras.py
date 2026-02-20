import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import APIRouter, HTTPException

from database.manager import DatabaseManager
from core.camera.camera_manager import CameraManager

router = APIRouter()
db = DatabaseManager()
camera_manager = CameraManager()

@router.get("/")
async def get_all_cameras():
    """Get all cameras and their status"""
    session = db.get_session()
    try:
        from database.models import Classroom
        
        classrooms = session.query(Classroom).all()
        
        cameras = []
        for classroom in classrooms:
            camera = camera_manager.get_camera(classroom.classroom_id)
            is_active = camera is not None and camera.is_opened()
            
            cameras.append({
                "classroom_id": classroom.classroom_id,
                "classroom_number": classroom.classroom_number,
                "camera_url": classroom.camera_url,
                "is_active": is_active
            })
            
            if camera:
                camera.release()
        
        return cameras
    finally:
        session.close()
        camera_manager.release_all()

@router.get("/{classroom_id}/test")
async def test_camera(classroom_id: int):
    """Test camera connection and capture frame"""
    frame = camera_manager.capture_frame(classroom_id)
    
    if frame is None:
        return {
            "classroom_id": classroom_id,
            "status": "failed",
            "message": "Cannot capture frame from camera"
        }
    
    return {
        "classroom_id": classroom_id,
        "status": "success",
        "frame_shape": frame.shape,
        "message": "Camera is working"
    }