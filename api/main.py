 
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import cv2

from core.camera.camera_manager import CameraManager
from core.detection.person_tracker import PersonTracker
from core.detection.face_detector import FaceDetector
from core.recognition.face_recognizer_openvino import FaceRecognizer
from database.manager import DatabaseManager

app = FastAPI()

camera_manager = CameraManager()
person_tracker = PersonTracker()
face_detector = FaceDetector()
recognizer = FaceRecognizer()
db = DatabaseManager()


def generate_frames():
    i = 0
    persons = []
    faces = {}

    while True:
        i += 1
        frame = camera_manager.capture_frame(classroom_id=1)

        if frame is None:
            continue

        if i % 4 == 0:
            persons = person_tracker.track(frame)
            faces.clear()

        for x1, y1, x2, y2, tid in persons:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            person_crop = frame[y1:y2, x1:x2]

            if i % 4 == 0:
                detected_faces = face_detector.detect(person_crop)
                if detected_faces:
                    faces[tid] = detected_faces[0]

            if tid in faces:
                fx1, fy1, fx2, fy2 = faces[tid]
                face_crop = person_crop[fy1:fy2, fx1:fx2]

                if face_crop.size > 0:
                    student_id, conf, scores = recognizer.recognize(face_crop)
                    st = db.get_student(student_id=student_id) if student_id else None
                    name = f"{st.student_name} {conf:.2f}" if st else "Unknown"

                    cv2.putText(
                        frame,
                        name,
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )

        # Encode frame as JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n'
        )


@app.get("/video")
def video_feed():
    return StreamingResponse(
        generate_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )
