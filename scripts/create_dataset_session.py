# scripts/create_dataset_session.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.manager import DatabaseManager
from datetime import datetime, timedelta

db = DatabaseManager()

# Enroll Dataset students first
dataset_students = [4, 5, 6, 7, 8]
section_id = 1

for student_id in dataset_students:
    try:
        db.enroll_student(student_id, section_id)
        print(f"✓ Enrolled student_id {student_id}")
    except:
        print(f"⚠ student_id {student_id} already enrolled")

# Create new session
now = datetime.now()
session_date = now.strftime('%Y-%m-%d')
start_time = now.strftime('%H:%M')
end_time = (now + timedelta(hours=1)).strftime('%H:%M')

session_id = db.create_session(
    section_id=1,
    session_date=session_date,
    start_time=start_time,
    end_time=end_time
)

print(f"\n✓ Created session {session_id}")
print(f"Time: {start_time} - {end_time}")