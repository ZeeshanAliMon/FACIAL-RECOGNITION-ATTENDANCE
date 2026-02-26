import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
import threading
import yaml
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

from database.manager import DatabaseManager
from core.camera.camera_manager import CameraManager
from core.detection.face_detector import FaceDetector
from core.recognition.face_recognizer_openvino import FaceRecognizer
from core.tracking.temporal_tracker import TemporalTracker
from services.attendance_service import AttendanceService


class AttendanceDaemon:
    def __init__(self, config_path='config/config.yaml'):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        self.db = DatabaseManager()
        self.camera_manager = CameraManager()
        self.face_detector = FaceDetector()
        self.face_recognizer = FaceRecognizer()
        self.attendance_service = AttendanceService(self.db, self.config)

        self.active_sessions = {}
        self.temporal_trackers = {}
        self._ending_sessions = set()

        self.detection_interval = self.config['system']['detection_interval']
        self.scheduler = BackgroundScheduler()

        print("[DAEMON] Attendance Daemon initialized")

    def start(self):
        self.scheduler.add_job(
            self.check_sessions,
            'interval',
            seconds=30,
            id='session_checker',
            max_instances=1,
            coalesce=True
        )
        self.scheduler.add_job(
            self.process_detections,
            'interval',
            seconds=self.detection_interval,
            id='detection_processor',
            max_instances=1,
            coalesce=True,
            misfire_grace_time=self.detection_interval
        )
        self.scheduler.start()
        print(f"[DAEMON] Started | Detection interval: {self.detection_interval}s")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()

    def check_sessions(self):
        active = self.db.get_active_sessions()
        current_ids = {s.session_id for s in active}

        for session in active:
            if session.session_id not in self.active_sessions and session.session_id not in self._ending_sessions:
                self.start_monitoring(session)

        ended_sessions = set(self.active_sessions.keys()) - current_ids
        for session_id in ended_sessions:
            if session_id not in self._ending_sessions:
                self.end_monitoring(session_id)

    def start_monitoring(self, session):
        print(f"[DAEMON] Starting session {session.session_id}")
        self.active_sessions[session.session_id] = session
        self.db.update_session_status(session.session_id, 'ongoing')

        enrolled = self.db.get_enrolled_students(session.section_id)
        student_ids = [s.student_id for s in enrolled]
        self.db.init_attendance(session.session_id, student_ids)

        self.temporal_trackers[session.session_id] = TemporalTracker(
            session.session_id,
            student_ids,
            detection_interval=self.detection_interval,
            grace_period=self.config['system']['grace_period']
        )
        print(f"[DAEMON] Monitoring {len(student_ids)} students for session {session.session_id}")

    def end_monitoring(self, session_id):
        print(f"[DAEMON] Ending session {session_id}")
        self._ending_sessions.add(session_id)

        # Remove immediately — stops process_session from touching this session
        self.active_sessions.pop(session_id, None)
        tracker = self.temporal_trackers.pop(session_id, None)

        # Release the camera for this session's classroom right now
        try:
            db_sess = self.db.get_session()
            from database.models import ClassSession, Section
            cs = db_sess.query(ClassSession).filter_by(session_id=session_id).first()
            if cs:
                section = db_sess.query(Section).filter_by(section_id=cs.section_id).first()
                if section:
                    self.camera_manager.release_camera(section.classroom_id)
                    print(f"[DAEMON] Camera released for classroom {section.classroom_id}")
            db_sess.close()
        except Exception as e:
            print(f"[DAEMON] Camera release error: {e}")

        # Finalize attendance synchronously (fast — just DB writes)
        try:
            if tracker:
                results = tracker.get_all_presence()
                threshold = self.config['system']['presence_threshold']

                for student_id, data in results.items():
                    if data['presence_ratio'] >= threshold:
                        status = 'Present'
                    elif data['presence_ratio'] >= 0.5:
                        status = 'Late'
                    else:
                        status = 'Absent'

                    self.db.update_attendance(
                        session_id,
                        student_id,
                        data['presence_minutes'],
                        data['presence_ratio'],
                        status,
                        data['first_seen'],
                        data['last_seen']
                    )

            self.db.update_session_status(session_id, 'completed')
            print(f"[DAEMON] Session {session_id} attendance finalized")

        except Exception as e:
            print(f"[DAEMON] Error finalizing attendance for session {session_id}: {e}")
        finally:
            self._ending_sessions.discard(session_id)

        # Send reports in background — emails are slow and must not block the daemon
        threading.Thread(
            target=self._send_reports_background,
            args=(session_id,),
            daemon=True
        ).start()

    def _send_reports_background(self, session_id):
        try:
            self.attendance_service.send_reports(session_id)
            print(f"[DAEMON] Session {session_id} reports sent")
        except Exception as e:
            print(f"[DAEMON] Report sending failed for session {session_id}: {e}")

    def process_detections(self):
        if not self.active_sessions:
            return

        print(f"[DAEMON] Processing {len(self.active_sessions)} active sessions")
        active_snapshot = list(self.active_sessions.items())

        for session_id, session in active_snapshot:
            if session_id not in self.active_sessions or session_id in self._ending_sessions:
                continue
            try:
                self.process_session(session_id, session)
            except Exception as e:
                print(f"[DAEMON] Error processing session {session_id}: {e}")

    def process_session(self, session_id, session):
        section = self.db.get_section_by_id(session.section_id)
        classroom = self.db.get_classroom_by_id(section.classroom_id)

        frames = []
        for _ in range(3):
            if session_id not in self.active_sessions or session_id in self._ending_sessions:
                print(f"[DAEMON] Session {session_id} ended mid-capture, aborting")
                return
            frame = self.camera_manager.capture_frame(classroom.classroom_id)
            if frame is not None:
                frames.append(frame)
            time.sleep(1.5)

        if session_id not in self.active_sessions or session_id in self._ending_sessions:
            print(f"[DAEMON] Session {session_id} ended before recognition, aborting")
            return

        if not frames:
            print(f"[DAEMON] No frames from classroom {classroom.classroom_number}")
            return

        detected_university_ids = set()
        detections = []
        timestamp = datetime.now().isoformat()

        for frame in frames:
            faces = self.face_detector.detect(frame)
            for fx1, fy1, fx2, fy2 in faces:
                face_crop = frame[fy1:fy2, fx1:fx2]
                if face_crop.size == 0:
                    continue

                university_id, confidence, scores = self.face_recognizer.recognize(face_crop)

                if university_id and university_id not in detected_university_ids:
                    detected_university_ids.add(university_id)

                    student = self.db.get_student(university_id=university_id)
                    if not student:
                        continue

                    detections.append((student.student_id, 1.0 - confidence))
                    self.db.log_detection(session_id, student.student_id, 1.0 - confidence, [fx1, fy1, fx2, fy2])
                    print(f"[DAEMON] Recognized {university_id} conf={1.0 - confidence:.3f}")

        if session_id not in self.temporal_trackers or session_id in self._ending_sessions:
            return

        self.temporal_trackers[session_id].update(detections, timestamp)
        print(f"[DAEMON] Session {session_id}: {len(detected_university_ids)} students detected")

    def stop(self):
        print("[DAEMON] Stopping...")
        self.scheduler.shutdown()
        self.camera_manager.release_all()
        print("[DAEMON] Stopped")


if __name__ == "__main__":
    daemon = AttendanceDaemon()
    daemon.start()