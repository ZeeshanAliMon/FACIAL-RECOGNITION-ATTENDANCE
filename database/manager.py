from database.models import *
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json

class DatabaseManager:
    def __init__(self, db_path='database/attendance_system.db'):
        self.engine = get_engine(db_path)
        self.Session = sessionmaker(bind=self.engine)
    
    def get_session(self):
        return self.Session()
    
    def add_student(self, university_id, name, email=None):
        session = self.get_session()
        try:
            student = Student(university_id=university_id, student_name=name, email=email)
            session.add(student)
            session.commit()
            return student.student_id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_student(self, student_id=None, university_id=None):
        session = self.get_session()
        try:
            if student_id:
                student = session.query(Student).filter_by(student_id=student_id).first()
            elif university_id:
                student = session.query(Student).filter_by(university_id=university_id).first()
            else:
                return None
            
            if student:
                session.expunge(student)
            return student
        finally:
            session.close()
    
    def get_all_students(self):
        session = self.get_session()
        try:
            students = session.query(Student).all()
            for s in students:
                session.expunge(s)
            return students
        finally:
            session.close()
    
    def enroll_student(self, student_id, section_id):
        session = self.get_session()
        try:
            enrollment = Enrollment(student_id=student_id, section_id=section_id)
            session.add(enrollment)
            session.commit()
            return enrollment.enrollment_id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_enrolled_students(self, section_id):
        
           
        session = self.get_session()
        try:
            from sqlalchemy.orm import joinedload
            
            enrollments = session.query(Enrollment)\
                .options(joinedload(Enrollment.student))\
                .filter_by(section_id=section_id)\
                .all()
            
            students = []
            for enrollment in enrollments:
                if enrollment.student:
                    session.expunge(enrollment.student)
                    students.append(enrollment.student)
            
            return students
        finally:
            session.close()
    
    def create_session(self, section_id, session_date, start_time, end_time):
        session = self.get_session()
        try:
            class_session = ClassSession(
                section_id=section_id,
                session_date=session_date,
                start_time=start_time,
                end_time=end_time,
                status='scheduled'
            )
            session.add(class_session)
            session.commit()
            return class_session.session_id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_active_sessions(self):
        session = self.get_session()
        try:
            now = datetime.now()
            current_date = now.strftime('%Y-%m-%d')
            current_time = now.strftime('%H:%M')
            
            sessions = session.query(ClassSession).filter(
                ClassSession.session_date == current_date,
                ClassSession.status.in_(['scheduled', 'ongoing']),
                ClassSession.start_time <= current_time,
                ClassSession.end_time >= current_time
            ).all()
            
            for s in sessions:
                session.expunge(s)
            return sessions
        finally:
            session.close()
    
    def update_session_status(self, session_id, status):
        session = self.get_session()
        try:
            class_session = session.query(ClassSession).filter_by(session_id=session_id).first()
            if class_session:
                class_session.status = status
                session.commit()
        finally:
            session.close()
    
    def init_attendance(self, session_id, student_ids):
        session = self.get_session()
        try:
            for student_id in student_ids:
                existing = session.query(Attendance).filter_by(
                    session_id=session_id,
                    student_id=student_id
                ).first()
                
                if not existing:
                    attendance = Attendance(
                        session_id=session_id,
                        student_id=student_id,
                        status='Absent'
                    )
                    session.add(attendance)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def update_attendance(self, session_id, student_id, presence_minutes, presence_ratio, status, first_seen=None, last_seen=None):
        session = self.get_session()
        try:
            attendance = session.query(Attendance).filter_by(
                session_id=session_id,
                student_id=student_id
            ).first()
            
            if attendance:
                attendance.presence_minutes = presence_minutes
                attendance.presence_ratio = presence_ratio
                attendance.status = status
                attendance.updated_at = datetime.now().isoformat()
                
                if first_seen and not attendance.first_seen:
                    attendance.first_seen = first_seen
                if last_seen:
                    attendance.last_seen = last_seen
                
                session.commit()
        finally:
            session.close()
    
    def log_detection(self, session_id, student_id, confidence, bbox_coords):
        session = self.get_session()
        try:
            log = DetectionLog(
                session_id=session_id,
                student_id=student_id,
                timestamp=datetime.now().isoformat(),
                confidence=confidence,
                bbox_coords=json.dumps(bbox_coords)
            )
            session.add(log)
            session.commit()
        finally:
            session.close()
    
    def get_attendance_report(self, session_id):
        session = self.get_session()
        try:
            attendance_records = session.query(Attendance).filter_by(session_id=session_id).all()
            
            report = []
            for record in attendance_records:
                student = session.query(Student).filter_by(student_id=record.student_id).first()
                report.append({
                    'university_id': student.university_id,
                    'student_name': student.student_name,
                    'presence_minutes': record.presence_minutes,
                    'presence_ratio': record.presence_ratio,
                    'status': record.status,
                    'first_seen': record.first_seen,
                    'last_seen': record.last_seen
                })
            
            return report
        finally:
            session.close()
    
    def get_classroom_by_id(self, classroom_id):
        session = self.get_session()
        try:
            classroom = session.query(Classroom).filter_by(classroom_id=classroom_id).first()
            if classroom:
                session.expunge(classroom)
            return classroom
        finally:
            session.close()
    
    def get_section_by_id(self, section_id):
        session = self.get_session()
        try:
            section = session.query(Section).filter_by(section_id=section_id).first()
            if section:
                session.expunge(section)
            return section
        finally:
            session.close()

    def delete_student(self, student_id):
        session = self.get_session()
        try:
            session.query(Student).filter_by(student_id=student_id).delete()
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()