 
from datetime import datetime

class PresenceCalculator:
    def __init__(self, detection_interval=600):
        self.detection_interval = detection_interval
    
    def calculate_presence_minutes(self, detection_count):
        return (detection_count * self.detection_interval) / 60
    
    def calculate_presence_ratio(self, presence_minutes, session_duration_minutes):
        if session_duration_minutes == 0:
            return 0.0
        return min(presence_minutes / session_duration_minutes, 1.0)
    
    def determine_status(self, presence_ratio, thresholds):
        present_threshold = thresholds.get('present', 0.75)
        late_threshold = thresholds.get('late', 0.50)
        
        if presence_ratio >= present_threshold:
            return 'Present'
        elif presence_ratio >= late_threshold:
            return 'Late'
        else:
            return 'Absent'
    
    def calculate_elapsed_minutes(self, start_time, end_time=None):
        if end_time is None:
            end_time = datetime.now()
        
        if isinstance(start_time, str):
            start_time = datetime.fromisoformat(start_time)
        if isinstance(end_time, str):
            end_time = datetime.fromisoformat(end_time)
        
        elapsed = (end_time - start_time).total_seconds() / 60
        return max(0, elapsed)