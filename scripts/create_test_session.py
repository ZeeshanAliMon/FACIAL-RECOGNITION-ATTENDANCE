import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.manager import DatabaseManager
from datetime import datetime, timedelta

db = DatabaseManager()

now = datetime.now()
session_date = now.strftime('%Y-%m-%d')
start_time = now.strftime('%H:%M')
end_time = (now + timedelta(hours=1)).strftime('%H:%M')

print("Creating test session...")
print(f"Date: {session_date}")
print(f"Time: {start_time} - {end_time}")

session_id = db.create_session(
    section_id=1,
    session_date=session_date,
    start_time=start_time,
    end_time=end_time
)

print(f"\n✓ Created session {session_id}")
print("\nEnrolling students...")

students = db.get_all_students()
for student in students[:3]:
    try:
        db.enroll_student(student.student_id, section_id=1)
        print(f"✓ Enrolled {student.student_name}")
    except:
        print(f"⚠ {student.student_name} already enrolled")

print("\n✓ Test session ready!")
print("Run: python services/attendance_daemon.py")