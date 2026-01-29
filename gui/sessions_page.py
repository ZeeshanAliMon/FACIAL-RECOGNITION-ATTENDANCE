import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk
from database.manager import DatabaseManager

class SessionsPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Sessions Management")
        self.root.geometry("1000x700")
        
        self.db = DatabaseManager()
        
        self.setup_ui()
        self.load_sessions()
    
    def setup_ui(self):
        title = Label(self.root, text="Class Sessions", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)
        
        Button(button_frame, text="Refresh", command=self.load_sessions, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        
        tree_frame = Frame(self.root)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree = ttk.Treeview(
            tree_frame, 
            yscrollcommand=scrollbar.set, 
            columns=("ID", "Date", "Start", "End", "Status"), 
            show="headings"
        )
        self.tree.pack(fill=BOTH, expand=True)
        
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading("ID", text="Session ID")
        self.tree.heading("Date", text="Date")
        self.tree.heading("Start", text="Start Time")
        self.tree.heading("End", text="End Time")
        self.tree.heading("Status", text="Status")
        
        self.tree.column("ID", width=100)
        self.tree.column("Date", width=150)
        self.tree.column("Start", width=150)
        self.tree.column("End", width=150)
        self.tree.column("Status", width=150)
        
        self.tree.tag_configure('ongoing', background='#d4edda')
        self.tree.tag_configure('completed', background='#e2e3e5')
        self.tree.tag_configure('scheduled', background='#fff3cd')
    
    def load_sessions(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        session = self.db.get_session()
        try:
            from database.models import ClassSession
            sessions = session.query(ClassSession).all()
            
            for s in sessions:
                self.tree.insert(
                    "", END,
                    values=(s.session_id, s.session_date, s.start_time, s.end_time, s.status),
                    tags=(s.status,)
                )
        finally:
            session.close()