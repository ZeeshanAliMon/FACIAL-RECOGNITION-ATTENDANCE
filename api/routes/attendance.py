import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from database.manager import DatabaseManager
from services.export_service import ExportService
from api.schemas import AttendanceReportResponse, AttendanceRecord

router = APIRouter()
db = DatabaseManager()
export_service = ExportService()

@router.get("/{session_id}", response_model=AttendanceReportResponse)
async def get_attendance_report(session_id: int):
    """Get attendance report for a session"""
    report_data = db.get_attendance_report(session_id)
    
    if not report_data:
        raise HTTPException(status_code=404, detail="No attendance data found")
    
    # Calculate statistics
    present = sum(1 for r in report_data if r['status'] == 'Present')
    absent = sum(1 for r in report_data if r['status'] == 'Absent')
    late = sum(1 for r in report_data if r['status'] == 'Late')
    
    return {
        "session_id": session_id,
        "records": report_data,
        "total_students": len(report_data),
        "present_count": present,
        "absent_count": absent,
        "late_count": late
    }

@router.get("/{session_id}/export")
async def export_attendance(session_id: int, format: str = "xlsx"):
    """Export attendance report as Excel or CSV"""
    report_data = db.get_attendance_report(session_id)
    
    if not report_data:
        raise HTTPException(status_code=404, detail="No attendance data found")
    
    # Get session info
    session = db.get_session()
    try:
        from database.models import ClassSession, Section, Course
        
        class_session = session.query(ClassSession).filter_by(session_id=session_id).first()
        if not class_session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        section = session.query(Section).filter_by(section_id=class_session.section_id).first()
        course = session.query(Course).filter_by(course_id=section.course_id).first() if section else None
        
        session_info = {
            'session_id': session_id,
            'date': class_session.session_date,
            'course_name': course.course_name if course else 'N/A'
        }
    finally:
        session.close()
    
    # Export
    if format == "xlsx":
        filepath = export_service.export_session_report(
            session_id, report_data, session_info, format='xlsx'
        )
    else:
        filepath = export_service.export_session_report(
            session_id, report_data, session_info, format='csv'
        )
    
    return FileResponse(
        filepath,
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' if format == 'xlsx' else 'text/csv',
        filename=os.path.basename(filepath)
    )

@router.get("/student/{student_id}/history")
async def get_student_attendance_history(student_id: int):
    """Get attendance history for a student"""
    student = db.get_student(student_id=student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    session = db.get_session()
    try:
        from database.models import Attendance, ClassSession
        
        records = session.query(Attendance, ClassSession)\
            .join(ClassSession, Attendance.session_id == ClassSession.session_id)\
            .filter(Attendance.student_id == student_id)\
            .order_by(ClassSession.session_date.desc())\
            .all()
        
        history = []
        for att, sess in records:
            history.append({
                "session_id": sess.session_id,
                "session_date": sess.session_date,
                "start_time": sess.start_time,
                "presence_minutes": att.presence_minutes,
                "presence_ratio": att.presence_ratio,
                "status": att.status
            })
        
        return {
            "student_id": student_id,
            "university_id": student.university_id,
            "student_name": student.student_name,
            "total_sessions": len(history),
            "present_count": sum(1 for h in history if h['status'] == 'Present'),
            "history": history
        }
    finally:
        session.close()