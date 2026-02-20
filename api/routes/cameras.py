import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import cv2
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from database.manager import DatabaseManager
from core.camera.camera_manager import CameraManager
from core.detection.person_tracker import PersonTracker

router = APIRouter()
db = DatabaseManager()
camera_manager = CameraManager()
person_tracker = PersonTracker()

@router.get("/")
async def get_all_cameras():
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
                camera_manager.cameras[classroom.classroom_id]['camera'] = None
        return cameras
    finally:
        session.close()

@router.get("/{classroom_id}/test")
async def test_camera(classroom_id: int):
    frame = camera_manager.capture_frame(classroom_id)
    if frame is None:
        return {"classroom_id": classroom_id, "status": "failed", "message": "Cannot capture frame from camera"}
    return {"classroom_id": classroom_id, "status": "success", "frame_shape": frame.shape, "message": "Camera is working"}

def generate_frames(classroom_id: int):
    while True:
        frame = camera_manager.capture_frame(classroom_id)
        if frame is None:
            break

        frame = cv2.resize(frame, (640, 480))
        persons = person_tracker.track(frame)

        for x1, y1, x2, y2, tid in persons:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"ID:{tid}", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        cv2.putText(frame, f"Students: {len(persons)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)

        _, buffer = cv2.imencode('.jpg', frame)
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@router.get("/{classroom_id}/stream")
async def live_stream(classroom_id: int):
    frame = camera_manager.capture_frame(classroom_id)
    if frame is None:
        raise HTTPException(status_code=404, detail=f"Camera for classroom {classroom_id} not available")
    return StreamingResponse(generate_frames(classroom_id), media_type="multipart/x-mixed-replace; boundary=frame")