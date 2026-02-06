import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os

class EmailService:
    def __init__(self, config):
        email_config = config.get('email', {})
        self.smtp_server = email_config.get('smtp_server', 'smtp.gmail.com')
        self.smtp_port = email_config.get('smtp_port', 587)
        self.sender_email = email_config.get('sender_email')
        self.sender_password = email_config.get('sender_password')
        self.use_tls = email_config.get('use_tls', True)
        self.enabled = email_config.get('enabled', False)
    
    def send_email(self, to_email, subject, body, attachments=None, html=False):
        if not self.enabled or not self.sender_email or not self.sender_password:
            print("[EMAIL] Email service not configured or disabled")
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            if html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            if attachments:
                for filepath in attachments:
                    if os.path.exists(filepath):
                        with open(filepath, 'rb') as f:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(f.read())
                            encoders.encode_base64(part)
                            filename = os.path.basename(filepath)
                            part.add_header('Content-Disposition', f'attachment; filename={filename}')
                            msg.attach(part)
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            print(f"[EMAIL] Sent to {to_email}: {subject}")
            return True
        except Exception as e:
            print(f"[EMAIL] Failed to send to {to_email}: {e}")
            return False
    
    def send_attendance_report(self, instructor_email, session_info, report_file):
        subject = f"Attendance Report - {session_info.get('course_name', 'Course')} - {session_info.get('date', '')}"
        
        body = f"""
Dear Instructor,

Please find attached the attendance report for:

Course: {session_info.get('course_name', 'N/A')}
Section: {session_info.get('section_number', 'N/A')}
Date: {session_info.get('date', 'N/A')}
Time: {session_info.get('start_time', 'N/A')} - {session_info.get('end_time', 'N/A')}

Total Students: {session_info.get('total_students', 0)}
Present: {session_info.get('present_count', 0)}
Absent: {session_info.get('absent_count', 0)}
Late: {session_info.get('late_count', 0)}

Attendance Rate: {session_info.get('attendance_rate', 0):.1f}%

Absent students are highlighted in red in the attached Excel file.

Best regards,
Attendance System
        """
        
        return self.send_email(instructor_email, subject, body, [report_file])
    
    def send_absence_notification(self, student_email, student_name, session_info):
        subject = "Attendance Notification - Absence Recorded"
        
        body = f"""
Dear {student_name},

You were marked as absent for the following class:

Course: {session_info.get('course_name', 'N/A')}
Section: {session_info.get('section_number', 'N/A')}
Date: {session_info.get('date', 'N/A')}
Time: {session_info.get('start_time', 'N/A')} - {session_info.get('end_time', 'N/A')}
Classroom: {session_info.get('classroom', 'N/A')}

If you were present and believe this is an error, please contact your instructor immediately.

Best regards,
Attendance System
        """
        
        return self.send_email(student_email, subject, body)
    
    def send_late_notification(self, student_email, student_name, session_info, presence_ratio):
        subject = "Attendance Notification - Late Arrival"
        
        body = f"""
Dear {student_name},

You were marked as late for the following class:

Course: {session_info.get('course_name', 'N/A')}
Section: {session_info.get('section_number', 'N/A')}
Date: {session_info.get('date', 'N/A')}
Time: {session_info.get('start_time', 'N/A')} - {session_info.get('end_time', 'N/A')}
Classroom: {session_info.get('classroom', 'N/A')}

Your presence time: {presence_ratio*100:.1f}%

Please ensure to arrive on time for future classes.

Best regards,
Attendance System
        """
        
        return self.send_email(student_email, subject, body)
    
    def send_daily_summary(self, instructor_emails, date, summary_file):
        subject = f"Daily Attendance Summary - {date}"
        
        body = f"""
Dear Instructors,

Please find attached the daily attendance summary for {date}.

The report includes all sessions from today with absent students highlighted.

Best regards,
Attendance System
        """
        
        for email in instructor_emails:
            self.send_email(email, subject, body, [summary_file])
        
        return True
    
    def send_bulk_notifications(self, notifications):
        results = []
        for notif in notifications:
            result = self.send_email(
                notif['email'],
                notif['subject'],
                notif['body'],
                notif.get('attachments')
            )
            results.append(result)
        return results