from datetime import datetime, timedelta
from database.manager import DatabaseManager

class SessionScheduler:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def create_sessions_for_week(self, section_id, start_date, days_of_week):
        section = self.db.get_section_by_id(section_id)
        if not section:
            return []
        
        created_sessions = []
        
        for day_offset in range(7):
            current_date = start_date + timedelta(days=day_offset)
            if current_date.weekday() in days_of_week:
                end_datetime = datetime.combine(current_date, datetime.strptime(section.start_time, '%H:%M').time())
                end_datetime += timedelta(minutes=section.duration_minutes)
                end_time = end_datetime.strftime('%H:%M')
                
                try:
                    session_id = self.db.create_session(
                        section_id=section_id,
                        session_date=current_date.strftime('%Y-%m-%d'),
                        start_time=section.start_time,
                        end_time=end_time
                    )
                    created_sessions.append(session_id)
                except Exception:
                    pass
        
        return created_sessions
    
    def get_todays_sessions(self):
        today = datetime.now().strftime('%Y-%m-%d')
        session = self.db.get_session()
        try:
            from database.models import ClassSession
            return session.query(ClassSession).filter_by(session_date=today).all()
        finally:
            session.close()