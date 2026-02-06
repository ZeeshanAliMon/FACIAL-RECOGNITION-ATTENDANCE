from datetime import datetime, timedelta
from database.manager import DatabaseManager

class SessionScheduler:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def create_sessions_for_week(self, section_id, start_date):
        section = self.db.get_section_by_id(section_id)
        
        if not section:
            return []
        
        schedule_type = section.schedule_type
        duration = section.duration_minutes
        start_time = section.start_time
        
        created_sessions = []
        
        days_map = {
            'STT': [0, 2, 3],  # Sunday, Tuesday, Thursday
            'MW': [1, 3]        # Monday, Wednesday
        }
        
        days = days_map.get(schedule_type, [])
        
        for day_offset in range(7):
            current_date = start_date + timedelta(days=day_offset)
            weekday = current_date.weekday()
            
            if weekday in days:
                end_datetime = datetime.combine(current_date, datetime.strptime(start_time, '%H:%M').time())
                end_datetime += timedelta(minutes=duration)
                end_time = end_datetime.strftime('%H:%M')
                
                try:
                    session_id = self.db.create_session(
                        section_id=section_id,
                        session_date=current_date.strftime('%Y-%m-%d'),
                        start_time=start_time,
                        end_time=end_time
                    )
                    created_sessions.append(session_id)
                except:
                    pass
        
        return created_sessions
    
    def get_todays_sessions(self):
        today = datetime.now().strftime('%Y-%m-%d')
        session = self.db.get_session()
        
        try:
            from database.models import ClassSession
            sessions = session.query(ClassSession).filter_by(session_date=today).all()
            return sessions
        finally:
            session.close()