import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import init_db, get_session, Classroom, Course, Section, Student
from datetime import datetime

def create_sample_data(session):
    print("Creating sample data...")
    
    classroom1 = Classroom(classroom_number="101", camera_url="rtsp://192.168.1.100/stream", camera_angle=35.0)
    classroom2 = Classroom(classroom_number="102", camera_url="rtsp://192.168.1.101/stream", camera_angle=40.0)
    classroom3 = Classroom(classroom_number="103", camera_url="0", camera_angle=0.0)
    
    session.add_all([classroom1, classroom2, classroom3])
    session.commit()
    
    course1 = Course(course_code="CS101", course_name="Introduction to Programming")
    course2 = Course(course_code="CS201", course_name="Data Structures")
    course3 = Course(course_code="MATH101", course_name="Calculus I")
    
    session.add_all([course1, course2, course3])
    session.commit()
    
    section1 = Section(
        course_id=course1.course_id,
        classroom_id=classroom1.classroom_id,
        section_number=1,
        schedule_type="STT",
        start_time="08:00",
        duration_minutes=90
    )
    
    section2 = Section(
        course_id=course1.course_id,
        classroom_id=classroom2.classroom_id,
        section_number=2,
        schedule_type="MW",
        start_time="10:00",
        duration_minutes=90
    )
    
    section3 = Section(
        course_id=course2.course_id,
        classroom_id=classroom1.classroom_id,
        section_number=1,
        schedule_type="STT",
        start_time="13:00",
        duration_minutes=60
    )
    
    session.add_all([section1, section2, section3])
    session.commit()
    
    student1 = Student(university_id="2021-CS-001", student_name="Ali Ahmed", email="ali@university.edu")
    student2 = Student(university_id="2021-CS-002", student_name="Sara Khan", email="sara@university.edu")
    student3 = Student(university_id="2021-CS-003", student_name="Hassan Ali", email="hassan@university.edu")
    
    session.add_all([student1, student2, student3])
    session.commit()
    
    print(f"✓ Created {session.query(Classroom).count()} classrooms")
    print(f"✓ Created {session.query(Course).count()} courses")
    print(f"✓ Created {session.query(Section).count()} sections")
    print(f"✓ Created {session.query(Student).count()} students")

def main():
    print("Initializing database...")
    
    os.makedirs('database', exist_ok=True)
    
    db_path = 'database/attendance_system.db'
    if os.path.exists(db_path):
        response = input(f"Database already exists at {db_path}. Delete and recreate? (y/n): ")
        if response.lower() == 'y':
            os.remove(db_path)
            print("Old database deleted.")
        else:
            print("Keeping existing database.")
            return
    
    engine = init_db(db_path)
    print(f"✓ Database created at {db_path}")
    
    db_session = get_session(engine)
    
    try:
        create_sample_data(db_session)
        print("\n✓ Database initialized successfully!")
        print("\nSample data:")
        print("- Classrooms: 101, 102, 103")
        print("- Courses: CS101, CS201, MATH101")
        print("- Students: Ali, Sara, Hassan")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        db_session.rollback()
    finally:
        db_session.close()

if __name__ == "__main__":
    main()