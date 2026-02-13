import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
import yaml
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

from database.manager import DatabaseManager
from core.camera.camera_manager import CameraManager
from core.detection.person_tracker import PersonTracker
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
        self.person_tracker = PersonTracker()
        self.face_detector = FaceDetector()
        self.face_recognizer = FaceRecognizer()
        self.attendance_service = AttendanceService(self.db, self.config)
        
        self.active_sessions = {}
        self.temporal_trackers = {}
        
        self.detection_interval = self.config['system']['detection_interval']
        self.scheduler = BackgroundScheduler()
        
        print("[DAEMON] Initialized")
    
    def start(self):
        self.scheduler.add_job(
            self.check_sessions,
            'interval',
            seconds=30,
            id='session_checker'
        )
        
        self.scheduler.add_job(
            self.process_detections,
            'interval',
            seconds=self.detection_interval,
            id='detection_processor'
        )
        
        self.scheduler.start()
        print(f"[DAEMON] Started | Detection interval: {self.detection_interval}s")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def check_sessions(self):
        try:
            active = self.db.get_active_sessions()
            current_ids = {s.session_id for s in active}
            
            for session in active:
                if session.session_id not in self.active_sessions:
                    self.start_monitoring(session)
            
            ended_sessions = set(self.active_sessions.keys()) - current_ids
            for session_id in ended_sessions:
                self.end_monitoring(session_id)
        except Exception as e:
            print(f"[DAEMON] Error checking sessions: {e}")
    
    def start_monitoring(self, session):
        try:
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
        except Exception as e:
            print(f"[DAEMON] Error starting session {session.session_id}: {e}")
            self.active_sessions.pop(session.session_id, None)
    
    def end_monitoring(self, session_id):
        print(f"[DAEMON] Ending session {session_id}")
        try:
            session = self.active_sessions[session_id]
            section = self.db.get_section_by_id(session.section_id)
            
            tracker = self.temporal_trackers[session_id]
            results = tracker.get_all_presence(section.duration_minutes)
            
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
            self.attendance_service.send_reports(session_id)
            print(f"[DAEMON] Session {session_id} completed")
        except Exception as e:
            print(f"[DAEMON] Error ending session {session_id}: {e}")
        finally:
            self.active_sessions.pop(session_id, None)
            self.temporal_trackers.pop(session_id, None)
    
    def process_detections(self):
        if not self.active_sessions:
            return
        
        for session_id, session in list(self.active_sessions.items()):
            try:
                self.process_session(session_id, session)
            except Exception as e:
                print(f"[DAEMON] Error processing session {session_id}: {e}")
    
    def process_session(self, session_id, session):
        section = self.db.get_section_by_id(session.section_id)
        classroom = self.db.get_classroom_by_id(section.classroom_id)
        
        frames = self.camera_manager.capture_with_zoom(classroom.classroom_id, num_frames=2)
        
        if not frames:
            print(f"[DAEMON] No frames from classroom {classroom.classroom_number}")
            return
        
        detections = []
        detected_ids = set()
        timestamp = datetime.now().isoformat()
        
        for frame, zoom in frames:
            persons = self.person_tracker.track(frame)
            
            for x1, y1, x2, y2, tid in persons:
                person_crop = frame[y1:y2, x1:x2]
                if person_crop.size == 0:
                    continue
                
                faces = self.face_detector.detect(person_crop)
                if not faces:
                    continue
                
                fx1, fy1, fx2, fy2 = faces[0]
                face_crop = person_crop[fy1:fy2, fx1:fx2]
                if face_crop.size == 0:
                    continue
                
                student_id, confidence = self.face_recognizer.recognize(face_crop)
                
                if student_id and student_id not in detected_ids:
                    detected_ids.add(student_id)
                    detections.append((student_id, 1.0 - confidence))
                    self.db.log_detection(session_id, student_id, 1.0 - confidence, [x1, y1, x2, y2])
                    print(f"[DAEMON] Recognized student {student_id} conf={1.0-confidence:.3f}")
        
        self.temporal_trackers[session_id].update(detections, timestamp)
        print(f"[DAEMON] Session {session_id}: {len(detected_ids)} students detected")
    
    def stop(self):
        print("[DAEMON] Stopping...")
        self.scheduler.shutdown()
        self.camera_manager.release_all()
        print("[DAEMON] Stopped")

if __name__ == "__main__":
    daemon = AttendanceDaemon()
    daemon.start()