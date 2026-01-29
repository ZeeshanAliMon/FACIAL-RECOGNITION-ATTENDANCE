# scripts/check_attendance.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.manager import DatabaseManager

db = DatabaseManager()

session_id = 1  # or 2
report = db.get_attendance_report(session_id)

print(f"\n=== Attendance Report for Session {session_id} ===\n")
for record in report:
    print(f"ID: {record['university_id']}")
    print(f"Name: {record['student_name']}")
    print(f"Presence: {record['presence_minutes']} min ({record['presence_ratio']*100:.1f}%)")
    print(f"Status: {record['status']}")
    print(f"First seen: {record['first_seen']}")
    print(f"Last seen: {record['last_seen']}")
    print("-" * 50)