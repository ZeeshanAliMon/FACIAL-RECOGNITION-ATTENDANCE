import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import cv2
from fastapi import APIRouter, HTTPException, Request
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
    cameras = []
    for classroom_id, cam_info in camera_manager.cameras.items():
        try:
            cam = camera_manager.get_camera(classroom_id)
            is_active = cam is not None and cam.is_opened()
            if cam:
                cam.release()
                camera_manager.cameras[classroom_id]['camera'] = None
        except:
            is_active = False
        cameras.append({
            "classroom_id": classroom_id,
            "classroom_number": cam_info['classroom_number'],
            "camera_url": cam_info['url'],
            "is_active": is_active
        })
    return cameras

@router.get("/{classroom_id}/test")
async def test_camera(classroom_id: int):
    frame = camera_manager.capture_frame(classroom_id)
    if frame is None:
        return {"classroom_id": classroom_id, "status": "failed", "message": "Cannot capture frame from camera"}
    return {"classroom_id": classroom_id, "status": "success", "frame_shape": frame.shape, "message": "Camera is working"}



def generate_frames(classroom_id: int):
    try:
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
    finally:
        cam_info = camera_manager.cameras.get(classroom_id)
        if cam_info and cam_info['camera']:
            cam_info['camera'].release()
            cam_info['camera'] = None
            print(f"[CAMERA] Released classroom {classroom_id}")

@router.get("/{classroom_id}/stream")
async def live_stream(classroom_id: int, request: Request):
    if classroom_id not in camera_manager.cameras:
        raise HTTPException(status_code=404, detail="Classroom not found in camera config")
    
    async def stream_with_disconnect():
        gen = generate_frames(classroom_id)
        try:
            for frame in gen:
                if await request.is_disconnected():
                    break
                yield frame
        finally:
            gen.close()
    
    return StreamingResponse(stream_with_disconnect(), media_type="multipart/x-mixed-replace; boundary=frame")