from sqlalchemy import create_engine, Column, Integer, String, Float, Text, BLOB, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime

Base = declarative_base()

class Classroom(Base):
    __tablename__ = 'classrooms'
    
    classroom_id = Column(Integer, primary_key=True, autoincrement=True)
    classroom_number = Column(String, unique=True, nullable=False)
    camera_url = Column(String)
    camera_angle = Column(Float)
    created_at = Column(String, default=lambda: datetime.now().isoformat())
    
    sections = relationship('Section', back_populates='classroom', cascade='all, delete-orphan')

class Course(Base):
    __tablename__ = 'courses'
    
    course_id = Column(Integer, primary_key=True, autoincrement=True)
    course_code = Column(String, unique=True, nullable=False)
    course_name = Column(String, nullable=False)
    created_at = Column(String, default=lambda: datetime.now().isoformat())
    
    sections = relationship('Section', back_populates='course', cascade='all, delete-orphan')

class Section(Base):
    __tablename__ = 'sections'
    
    section_id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey('courses.course_id', ondelete='CASCADE'), nullable=False)
    classroom_id = Column(Integer, ForeignKey('classrooms.classroom_id', ondelete='CASCADE'), nullable=False)
    section_number = Column(Integer, nullable=False)
    schedule_type = Column(String, nullable=False)
    start_time = Column(String, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    created_at = Column(String, default=lambda: datetime.now().isoformat())
    
    __table_args__ = (
        CheckConstraint("schedule_type IN ('STT', 'MW')", name='check_schedule_type'),
        UniqueConstraint('course_id', 'section_number', name='unique_course_section'),
    )
    
    course = relationship('Course', back_populates='sections')
    classroom = relationship('Classroom', back_populates='sections')
    enrollments = relationship('Enrollment', back_populates='section', cascade='all, delete-orphan')
    sessions = relationship('ClassSession', back_populates='section', cascade='all, delete-orphan')

class Student(Base):
    __tablename__ = 'students'
    
    student_id = Column(Integer, primary_key=True, autoincrement=True)
    university_id = Column(String, unique=True, nullable=False)
    student_name = Column(String, nullable=False)
    email = Column(String)
    created_at = Column(String, default=lambda: datetime.now().isoformat())
    
    enrollments = relationship('Enrollment', back_populates='student', cascade='all, delete-orphan')
    attendance = relationship('Attendance', back_populates='student', cascade='all, delete-orphan')
    face_embeddings = relationship('FaceEmbedding', back_populates='student', cascade='all, delete-orphan')
    detection_logs = relationship('DetectionLog', back_populates='student')

class Enrollment(Base):
    __tablename__ = 'enrollments'
    
    enrollment_id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey('students.student_id', ondelete='CASCADE'), nullable=False)
    section_id = Column(Integer, ForeignKey('sections.section_id', ondelete='CASCADE'), nullable=False)
    enrolled_at = Column(String, default=lambda: datetime.now().isoformat())
    
    __table_args__ = (
        UniqueConstraint('student_id', 'section_id', name='unique_student_section'),
    )
    
    student = relationship('Student', back_populates='enrollments')
    section = relationship('Section', back_populates='enrollments')

class ClassSession(Base):
    __tablename__ = 'class_sessions'
    
    session_id = Column(Integer, primary_key=True, autoincrement=True)
    section_id = Column(Integer, ForeignKey('sections.section_id', ondelete='CASCADE'), nullable=False)
    session_date = Column(String, nullable=False)
    start_time = Column(String, nullable=False)
    end_time = Column(String, nullable=False)
    status = Column(String, default='scheduled')
    created_at = Column(String, default=lambda: datetime.now().isoformat())
    
    __table_args__ = (
        CheckConstraint("status IN ('scheduled', 'ongoing', 'completed', 'cancelled')", name='check_status'),
        UniqueConstraint('section_id', 'session_date', 'start_time', name='unique_session'),
    )
    
    section = relationship('Section', back_populates='sessions')
    attendance = relationship('Attendance', back_populates='session', cascade='all, delete-orphan')
    detection_logs = relationship('DetectionLog', back_populates='session', cascade='all, delete-orphan')

class Attendance(Base):
    __tablename__ = 'attendance'
    
    attendance_id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey('class_sessions.session_id', ondelete='CASCADE'), nullable=False)
    student_id = Column(Integer, ForeignKey('students.student_id', ondelete='CASCADE'), nullable=False)
    presence_minutes = Column(Integer, default=0)
    presence_ratio = Column(Float, default=0.0)
    status = Column(String, default='Absent')
    first_seen = Column(String)
    last_seen = Column(String)
    updated_at = Column(String, default=lambda: datetime.now().isoformat())
    
    __table_args__ = (
        CheckConstraint("status IN ('Present', 'Absent', 'Late')", name='check_attendance_status'),
        UniqueConstraint('session_id', 'student_id', name='unique_session_student'),
    )
    
    session = relationship('ClassSession', back_populates='attendance')
    student = relationship('Student', back_populates='attendance')

class FaceEmbedding(Base):
    __tablename__ = 'face_embeddings'
    
    embedding_id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey('students.student_id', ondelete='CASCADE'), nullable=False)
    embedding_vector = Column(BLOB, nullable=False)
    image_path = Column(String)
    created_at = Column(String, default=lambda: datetime.now().isoformat())
    
    student = relationship('Student', back_populates='face_embeddings')

class DetectionLog(Base):
    __tablename__ = 'detection_logs'
    
    log_id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey('class_sessions.session_id', ondelete='CASCADE'), nullable=False)
    student_id = Column(Integer, ForeignKey('students.student_id', ondelete='SET NULL'))
    timestamp = Column(String, nullable=False)
    confidence = Column(Float)
    bbox_coords = Column(String)
    
    session = relationship('ClassSession', back_populates='detection_logs')
    student = relationship('Student', back_populates='detection_logs')

def get_engine(db_path='database/attendance_system.db'):
    return create_engine(f'sqlite:///{db_path}', echo=False)

def get_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()

def init_db(db_path='database/attendance_system.db'):
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine