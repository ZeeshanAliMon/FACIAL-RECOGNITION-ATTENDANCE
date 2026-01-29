import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox, filedialog
from database.manager import DatabaseManager
import pandas as pd

class AttendancePage:
    def __init__(self, root):
        self.root = root
        self.root.title("Attendance Records")
        self.root.geometry("1200x700")
        
        self.db = DatabaseManager()
        
        self.setup_ui()
        self.load_sessions()
    
    def setup_ui(self):
        title = Label(self.root, text="Attendance Records", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        control_frame = Frame(self.root)
        control_frame.pack(fill=X, padx=10, pady=5)
        
        Label(control_frame, text="Select Session:", font=("Arial", 12)).pack(side=LEFT, padx=5)
        
        self.session_var = StringVar()
        self.session_combo = ttk.Combobox(control_frame, textvariable=self.session_var, width=40)
        self.session_combo.pack(side=LEFT, padx=5)
        self.session_combo.bind("<<ComboboxSelected>>", lambda e: self.load_attendance())
        
        Button(control_frame, text="Export Excel", command=self.export_excel, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(control_frame, text="Refresh", command=self.load_sessions, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        
        tree_frame = Frame(self.root)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree = ttk.Treeview(
            tree_frame, 
            yscrollcommand=scrollbar.set, 
            columns=("ID", "Name", "Minutes", "Ratio", "Status", "First", "Last"), 
            show="headings"
        )
        self.tree.pack(fill=BOTH, expand=True)
        
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading("ID", text="University ID")
        self.tree.heading("Name", text="Name")
        self.tree.heading("Minutes", text="Presence (min)")
        self.tree.heading("Ratio", text="Presence %")
        self.tree.heading("Status", text="Status")
        self.tree.heading("First", text="First Seen")
        self.tree.heading("Last", text="Last Seen")
        
        self.tree.column("ID", width=120)
        self.tree.column("Name", width=200)
        self.tree.column("Minutes", width=120)
        self.tree.column("Ratio", width=100)
        self.tree.column("Status", width=100)
        self.tree.column("First", width=150)
        self.tree.column("Last", width=150)
        
        self.tree.tag_configure('Present', background='#d4edda')
        self.tree.tag_configure('Absent', background='#f8d7da')
        self.tree.tag_configure('Late', background='#fff3cd')
    
    def load_sessions(self):
        session = self.db.get_session()
        try:
            from database.models import ClassSession
            sessions = session.query(ClassSession).all()
            
            session_list = [f"Session {s.session_id} - {s.session_date} {s.start_time}" for s in sessions]
            self.session_combo['values'] = session_list
            
            if session_list:
                self.session_combo.current(0)
                self.load_attendance()
        finally:
            session.close()
    
    def load_attendance(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        selected = self.session_var.get()
        if not selected:
            return
        
        session_id = int(selected.split()[1])
        
        report = self.db.get_attendance_report(session_id)
        
        for record in report:
            ratio = f"{record['presence_ratio']*100:.1f}%"
            first = record['first_seen'][:19] if record['first_seen'] else "N/A"
            last = record['last_seen'][:19] if record['last_seen'] else "N/A"
            
            tag = record['status']
            
            self.tree.insert(
                "", END, 
                values=(
                    record['university_id'],
                    record['student_name'],
                    record['presence_minutes'],
                    ratio,
                    record['status'],
                    first,
                    last
                ),
                tags=(tag,)
            )
    
    def export_excel(self):
        selected = self.session_var.get()
        if not selected:
            messagebox.showwarning("Warning", "Please select a session first!")
            return
        
        session_id = int(selected.split()[1])
        report = self.db.get_attendance_report(session_id)
        
        if not report:
            messagebox.showwarning("Warning", "No attendance data to export!")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
        )
        
        if filepath:
            df = pd.DataFrame(report)
            df['presence_ratio'] = df['presence_ratio'] * 100
            df.to_excel(filepath, index=False)
            messagebox.showinfo("Success", f"Exported to {filepath}")