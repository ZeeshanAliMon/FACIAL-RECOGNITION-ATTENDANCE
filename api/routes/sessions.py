 
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import APIRouter, HTTPException
from typing import List
from datetime import datetime, timedelta

from database.manager import DatabaseManager
from api.schemas import SessionCreate, SessionResponse

router = APIRouter()
db = DatabaseManager()

@router.get("/", response_model=List[SessionResponse])
async def get_all_sessions(status: str = None):
    """Get all sessions, optionally filtered by status"""
    session = db.get_session()
    try:
        from database.models import ClassSession
        
        query = session.query(ClassSession)
        if status:
            query = query.filter_by(status=status)
        
        sessions = query.order_by(ClassSession.session_date.desc()).all()
        
        result = []
        for s in sessions:
            session.expunge(s)
            result.append({
                "session_id": s.session_id,
                "section_id": s.section_id,
                "session_date": s.session_date,
                "start_time": s.start_time,
                "end_time": s.end_time,
                "status": s.status
            })
        
        return result
    finally:
        session.close()

@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: int):
    """Get session by ID"""
    session = db.get_session()
    try:
        from database.models import ClassSession
        
        s = session.query(ClassSession).filter_by(session_id=session_id).first()
        if not s:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session.expunge(s)
        return {
            "session_id": s.session_id,
            "section_id": s.section_id,
            "session_date": s.session_date,
            "start_time": s.start_time,
            "end_time": s.end_time,
            "status": s.status
        }
    finally:
        session.close()

@router.post("/", response_model=SessionResponse)
async def create_session(session_data: SessionCreate):
    """Create new session"""
    try:
        # Calculate end time
        start_dt = datetime.strptime(f"{session_data.session_date} {session_data.start_time}", "%Y-%m-%d %H:%M")
        end_dt = start_dt + timedelta(minutes=session_data.duration_minutes)
        end_time = end_dt.strftime("%H:%M")
        
        session_id = db.create_session(
            section_id=session_data.section_id,
            session_date=session_data.session_date,
            start_time=session_data.start_time,
            end_time=end_time
        )
        
        # Initialize attendance
        enrolled = db.get_enrolled_students(session_data.section_id)
        student_ids = [s.student_id for s in enrolled]
        db.init_attendance(session_id, student_ids)
        
        # Get created session
        session = db.get_session()
        try:
            from database.models import ClassSession
            s = session.query(ClassSession).filter_by(session_id=session_id).first()
            session.expunge(s)
            
            return {
                "session_id": s.session_id,
                "section_id": s.section_id,
                "session_date": s.session_date,
                "start_time": s.start_time,
                "end_time": s.end_time,
                "status": s.status
            }
        finally:
            session.close()
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/active/list")
async def get_active_sessions():
    """Get currently active sessions"""
    active = db.get_active_sessions()
    return [
        {
            "session_id": s.session_id,
            "section_id": s.section_id,
            "session_date": s.session_date,
            "start_time": s.start_time,
            "end_time": s.end_time,
            "status": s.status
        }
        for s in active
    ]

@router.delete("/{session_id}")
async def delete_session(session_id: int):
    """Delete session"""
    session = db.get_session()
    try:
        from database.models import ClassSession
        
        s = session.query(ClassSession).filter_by(session_id=session_id).first()
        if not s:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session.delete(s)
        session.commit()
        
        return {"message": "Session deleted successfully"}
    finally:
        session.close()