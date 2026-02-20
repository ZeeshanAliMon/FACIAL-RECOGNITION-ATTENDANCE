from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, time

# Student schemas
class StudentCreate(BaseModel):
    university_id: str
    student_name: str
    email: Optional[str] = None

class StudentResponse(BaseModel):
    student_id: int
    university_id: str
    student_name: str
    email: Optional[str]
    has_embedding: bool
    
    class Config:
        from_attributes = True

# Session schemas
class SessionCreate(BaseModel):
    section_id: int
    session_date: str  # YYYY-MM-DD
    start_time: str    # HH:MM
    duration_minutes: int = 90

class SessionResponse(BaseModel):
    session_id: int
    section_id: int
    session_date: str
    start_time: str
    end_time: str
    status: str
    
    class Config:
        from_attributes = True

# Attendance schemas
class AttendanceRecord(BaseModel):
    university_id: str
    student_name: str
    presence_minutes: int
    presence_ratio: float
    status: str
    first_seen: Optional[str]
    last_seen: Optional[str]

class AttendanceReportResponse(BaseModel):
    session_id: int
    records: List[AttendanceRecord]
    total_students: int
    present_count: int
    absent_count: int
    late_count: int

# Camera schemas
class CameraStatus(BaseModel):
    classroom_id: int
    classroom_number: str
    is_active: bool
    camera_url: str