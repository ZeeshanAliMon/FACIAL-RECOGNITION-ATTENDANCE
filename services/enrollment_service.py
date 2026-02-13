from datetime import datetime, timedelta
from database.manager import DatabaseManager

class EnrollmentService:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def enroll_students_bulk(self, section_id, student_ids):
        success = 0
        skipped = 0
        for student_id in student_ids:
            try:
                self.db.enroll_student(student_id, section_id)
                success += 1
            except Exception:
                skipped += 1
        return success, skipped
    
    def get_todays_sessions(self):
        today = datetime.now().strftime('%Y-%m-%d')
        session = self.db.get_session()
        try:
            from database.models import ClassSession
            return session.query(ClassSession).filter_by(session_date=today).all()
        finally:
            session.close()