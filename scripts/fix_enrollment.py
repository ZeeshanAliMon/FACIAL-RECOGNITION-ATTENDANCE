# scripts/fix_enrollment.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.manager import DatabaseManager

db = DatabaseManager()

# Get Dataset students (IDs 4-8)
dataset_students = [4, 5, 6, 7, 8]  # akbar, Ali, Salman, Shah, wajahat

section_id = 1

for student_id in dataset_students:
    try:
        db.enroll_student(student_id, section_id)
        print(f"✓ Enrolled student_id {student_id}")
    except Exception as e:
        print(f"⚠ student_id {student_id}: {e}")

print("\n✓ Enrollments updated!")