import os
from datetime import datetime
from services.export_service import ExportService
from services.email_service import EmailService

class AttendanceService:
    def __init__(self, db_manager, config):
        self.db = db_manager
        self.config = config
        self.export_service = ExportService(
            config.get('export', {}).get('output_dir', 'reports/')
        )
        self.email_service = EmailService(config)
    
    def send_reports(self, session_id):
        report_data = self.generate_report(session_id)
        session_info = self.get_session_info(session_id)
        
        report_file = self.export_service.export_session_report(
            session_id,
            report_data,
            session_info,
            format='xlsx'
        )
        
        print(f"[SERVICE] Report saved: {report_file}")
        
        self.send_instructor_email(session_id, session_info, report_file, report_data)
        self.send_student_notifications(session_id, session_info, report_data)
        
        return report_file
    
    def generate_report(self, session_id):
        return self.db.get_attendance_report(session_id)
    
    def get_session_info(self, session_id):
        db_session = self.db.get_session()
        try:
            from database.models import ClassSession, Section, Course, Classroom
            class_session = db_session.query(ClassSession).filter_by(session_id=session_id).first()
            if not class_session:
                return {}

            section = db_session.query(Section).filter_by(section_id=class_session.section_id).first()
            course = db_session.query(Course).filter_by(course_id=section.course_id).first() if section else None
            classroom = db_session.query(Classroom).filter_by(classroom_id=section.classroom_id).first() if section else None

            return {
                'session_id': session_id,
                'date': class_session.session_date,
                'start_time': class_session.start_time,
                'end_time': class_session.end_time,
                'course_name': course.course_name if course else 'N/A',
                'course_code': course.course_code if course else 'N/A',
                'section_number': section.section_number if section else 'N/A',
                'classroom': classroom.classroom_number if classroom else 'N/A',
                'instructor_email': section.instructor_email if section else None,  # per-section email
            }
        finally:
            db_session.close()

    def send_instructor_email(self, session_id, session_info, report_file, report_data):
        if not self.email_service.enabled:
            return

        # use section's instructor_email, fall back to config
        instructor_email = (
            session_info.get('instructor_email')
            or self.config.get('email', {}).get('instructor_email')
        )
        if not instructor_email:
            print("[SERVICE] No instructor email configured, skipping instructor report")
            return

        present = sum(1 for r in report_data if r['status'] == 'Present')
        absent = sum(1 for r in report_data if r['status'] == 'Absent')
        late = sum(1 for r in report_data if r['status'] == 'Late')
        total = len(report_data)

        session_info.update({
            'total_students': total,
            'present_count': present,
            'absent_count': absent,
            'late_count': late,
            'attendance_rate': (present / total * 100) if total > 0 else 0
        })

        self.email_service.send_attendance_report(instructor_email, session_info, report_file)
    
    def send_student_notifications(self, session_id, session_info, report_data):
        if not self.email_service.enabled:
            return
        
        for record in report_data:
            student = self.db.get_student(university_id=record['university_id'])
            
            if not student or not student.email:
                continue
            
            if record['status'] == 'Absent':
                self.email_service.send_absence_notification(
                    student.email,
                    student.student_name,
                    session_info
                )
            elif record['status'] == 'Late':
                self.email_service.send_late_notification(
                    student.email,
                    student.student_name,
                    session_info,
                    record['presence_ratio']
                )
    
    def generate_daily_report(self, date):
        db_session = self.db.get_session()
        try:
            from database.models import ClassSession
            
            sessions = db_session.query(ClassSession).filter_by(
                session_date=date,
                status='completed'
            ).all()
            
            all_sessions_data = {}
            for session in sessions:
                report = self.generate_report(session.session_id)
                all_sessions_data[session.session_id] = report
            
            if not all_sessions_data:
                return None
            
            report_file = self.export_service.export_daily_summary(date, all_sessions_data)
            
            instructor_emails = [self.config.get('email', {}).get('instructor_email', 'instructor@university.edu')]
            self.email_service.send_daily_summary(instructor_emails, date, report_file)
            
            return report_file
        finally:
            db_session.close()