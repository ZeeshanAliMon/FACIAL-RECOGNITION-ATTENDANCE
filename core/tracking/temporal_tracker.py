from datetime import datetime

class TemporalTracker:
    def __init__(self, session_id, enrolled_student_ids, detection_interval=10, grace_period=1200):
        self.session_id = session_id
        self.detection_interval = detection_interval
        self.grace_period = grace_period
        self.start_time = datetime.now()
        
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
        for student_id, confidence in detections:
            if student_id in self.student_tracking:
                track = self.student_tracking[student_id]
                
                if track['first_seen'] is None:
                    track['first_seen'] = timestamp
                
                track['last_seen'] = timestamp
                track['detections'].append({'timestamp': timestamp, 'confidence': confidence})
                track['present_intervals'] += 1
        
        for student_id in self.student_tracking:
            self.student_tracking[student_id]['total_intervals'] += 1
    
    def calculate_presence(self, student_id):
        if student_id not in self.student_tracking:
            return 0, 0.0
        
        track = self.student_tracking[student_id]
        
        if track['first_seen'] is None:
            return 0, 0.0
        
        total = track['total_intervals']
        if total == 0:
            return 0, 0.0
        
        presence_ratio = round(track['present_intervals'] / total, 3)
        elapsed_minutes = (datetime.now() - self.start_time).total_seconds() / 60
        presence_minutes = int(presence_ratio * elapsed_minutes)
        
        return presence_minutes, presence_ratio
    
    def get_all_presence(self, session_duration_minutes=None):
        results = {}
        for student_id in self.student_tracking:
            minutes, ratio = self.calculate_presence(student_id)
            results[student_id] = {
                'presence_minutes': minutes,
                'presence_ratio': ratio,
                'first_seen': self.student_tracking[student_id]['first_seen'],
                'last_seen': self.student_tracking[student_id]['last_seen']
            }
        return results