import pandas as pd
import os
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font

class ExportService:
    def __init__(self, output_dir='reports/'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def export_to_excel(self, data, filename=None, highlight_absent=True):
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"attendance_{timestamp}.xlsx"
        
        filepath = os.path.join(self.output_dir, filename)
        
        df = pd.DataFrame(data)
        df['presence_ratio'] = (df['presence_ratio'] * 100).round(1)
        df.rename(columns={'presence_ratio': 'presence_percentage'}, inplace=True)
        
        df.to_excel(filepath, sheet_name='Attendance', index=False, engine='openpyxl')
        
        if highlight_absent:
            wb = load_workbook(filepath)
            ws = wb['Attendance']
            
            red_fill = PatternFill(start_color='FFCDD2', end_color='FFCDD2', fill_type='solid')
            yellow_fill = PatternFill(start_color='FFF9C4', end_color='FFF9C4', fill_type='solid')
            green_fill = PatternFill(start_color='C8E6C9', end_color='C8E6C9', fill_type='solid')
            bold_font = Font(bold=True)
            
            status_col = None
            for col_idx, cell in enumerate(ws[1], 1):
                cell.font = bold_font
                if cell.value == 'status':
                    status_col = col_idx
            
            if status_col:
                for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                    status_cell = row[status_col - 1]
                    status = status_cell.value
                    
                    if status == 'Absent':
                        for cell in row:
                            cell.fill = red_fill
                    elif status == 'Late':
                        for cell in row:
                            cell.fill = yellow_fill
                    elif status == 'Present':
                        for cell in row:
                            cell.fill = green_fill
            
            for col in ws.columns:
                max_length = 0
                col_letter = col[0].column_letter
                for cell in col:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                ws.column_dimensions[col_letter].width = max_length + 2
            
            wb.save(filepath)
        
        return filepath
    
    def export_to_csv(self, data, filename=None):
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"attendance_{timestamp}.csv"
        
        filepath = os.path.join(self.output_dir, filename)
        
        df = pd.DataFrame(data)
        df['presence_ratio'] = (df['presence_ratio'] * 100).round(1)
        df.to_csv(filepath, index=False)
        
        return filepath
    
    def export_session_report(self, session_id, attendance_data, session_info=None, format='xlsx'):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if session_info:
            filename = f"session_{session_id}_{session_info.get('date', '')}_{timestamp}.{format}"
        else:
            filename = f"session_{session_id}_{timestamp}.{format}"
        
        if format == 'xlsx':
            return self.export_to_excel(attendance_data, filename, highlight_absent=True)
        else:
            return self.export_to_csv(attendance_data, filename)
    
    def export_daily_summary(self, date, all_sessions_data):
        timestamp = datetime.now().strftime('%H%M%S')
        filename = f"daily_report_{date}_{timestamp}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            for session_id, data in all_sessions_data.items():
                df = pd.DataFrame(data)
                df['presence_ratio'] = (df['presence_ratio'] * 100).round(1)
                sheet_name = f"Session_{session_id}"[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        wb = load_workbook(filepath)
        red_fill = PatternFill(start_color='FFCDD2', end_color='FFCDD2', fill_type='solid')
        
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            status_col = None
            
            for col_idx, cell in enumerate(ws[1], 1):
                if cell.value == 'status':
                    status_col = col_idx
                    break
            
            if status_col:
                for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                    if row[status_col - 1].value == 'Absent':
                        for cell in row:
                            cell.fill = red_fill
        
        wb.save(filepath)
        return filepath