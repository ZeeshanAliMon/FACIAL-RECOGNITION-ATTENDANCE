 
import pandas as pd
import os
from datetime import datetime

class AttendanceService:
    def __init__(self, db_manager, config):
        self.db = db_manager
        self.config = config
        self.output_dir = config.get('export', {}).get('output_dir', 'reports/')
        os.makedirs(self.output_dir, exist_ok=True)
    
    def send_reports(self, session_id):
        report = self.generate_report(session_id)
        filepath = self.export_report(session_id, report)
        print(f"[SERVICE] Report saved: {filepath}")
    
    def generate_report(self, session_id):
        return self.db.get_attendance_report(session_id)
    
    def export_report(self, session_id, report):
        df = pd.DataFrame(report)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"attendance_session_{session_id}_{timestamp}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        
        df.to_excel(filepath, index=False)
        
        return filepath