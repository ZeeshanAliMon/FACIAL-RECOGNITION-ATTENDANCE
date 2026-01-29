from datetime import datetime, timedelta
from collections import defaultdict

class TemporalTracker:
    def __init__(self, session_id, enrolled_student_ids, grace_period=1200):
        self.session_id = session_id
        self.grace_period = grace_period
        
        self.student_tracking = {
            student_id: {
                'first_seen': None,
                'last_seen': None,
                'detections': [],
                'total_intervals': 0,
                'present_intervals': 0
            }
            for student_id in enrolled_student_ids
        }
    
    def update(self, detections, timestamp):
        detected_ids = set()
        
        for student_id, confidence in detections:
            if student_id in self.student_tracking:
                detected_ids.add(student_id)
                track = self.student_tracking[student_id]
                
                if track['first_seen'] is None:
                    track['first_seen'] = timestamp
                
                track['last_seen'] = timestamp
                track['detections'].append({
                    'timestamp': timestamp,
                    'confidence': confidence
                })
                track['present_intervals'] += 1
        
        for student_id in self.student_tracking:
            self.student_tracking[student_id]['total_intervals'] += 1
    
    def calculate_presence(self, student_id, session_duration_minutes):
        if student_id not in self.student_tracking:
            return 0, 0.0
        
        track = self.student_tracking[student_id]
        
        if track['first_seen'] is None:
            return 0, 0.0
        
        presence_minutes = track['present_intervals'] * (self.grace_period / 60)
        presence_ratio = min(presence_minutes / session_duration_minutes, 1.0)
        
        return int(presence_minutes), round(presence_ratio, 3)
    
    def get_all_presence(self, session_duration_minutes):
        results = {}
        for student_id in self.student_tracking:
            minutes, ratio = self.calculate_presence(student_id, session_duration_minutes)
            results[student_id] = {
                'presence_minutes': minutes,
                'presence_ratio': ratio,
                'first_seen': self.student_tracking[student_id]['first_seen'],
                'last_seen': self.student_tracking[student_id]['last_seen']
            }
        return results