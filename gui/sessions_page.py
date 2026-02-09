import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from database.manager import DatabaseManager

class SessionsPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Sessions Management")
        self.root.geometry("1200x800")
        
        self.db = DatabaseManager()
        
        self.setup_ui()
        self.load_sessions()
    
    def setup_ui(self):
        title = Label(self.root, text="Class Sessions Management", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)
        
        Button(button_frame, text="Create Session", command=self.create_session, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Auto-Generate Week", command=self.auto_generate_week, bg="#3498db", fg="white", width=18).pack(side=LEFT, padx=5)
        Button(button_frame, text="Delete Session", command=self.delete_session, bg="#e74c3c", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh", command=self.load_sessions, bg="#95a5a6", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back", command=self.root.destroy, bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)
        
        filter_frame = Frame(self.root)
        filter_frame.pack(fill=X, padx=10, pady=5)
        
        Label(filter_frame, text="Filter by Status:").pack(side=LEFT, padx=5)
        self.status_filter = StringVar(value="All")
        ttk.Combobox(filter_frame, textvariable=self.status_filter, 
                    values=["All", "scheduled", "ongoing", "completed", "cancelled"],
                    width=15).pack(side=LEFT, padx=5)
        Button(filter_frame, text="Apply Filter", command=self.load_sessions, bg="#3498db", fg="white", width=12).pack(side=LEFT, padx=5)
        
        tree_frame = Frame(self.root)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree = ttk.Treeview(
            tree_frame, 
            yscrollcommand=scrollbar.set, 
            columns=("ID", "Course", "Section", "Classroom", "Date", "Start", "End", "Status"), 
            show="headings"
        )
        self.tree.pack(fill=BOTH, expand=True)
        
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading("ID", text="Session ID")
        self.tree.heading("Course", text="Course")
        self.tree.heading("Section", text="Section")
        self.tree.heading("Classroom", text="Classroom")
        self.tree.heading("Date", text="Date")
        self.tree.heading("Start", text="Start Time")
        self.tree.heading("End", text="End Time")
        self.tree.heading("Status", text="Status")
        
        self.tree.column("ID", width=80)
        self.tree.column("Course", width=150)
        self.tree.column("Section", width=80)
        self.tree.column("Classroom", width=100)
        self.tree.column("Date", width=120)
        self.tree.column("Start", width=100)
        self.tree.column("End", width=100)
        self.tree.column("Status", width=100)
        
        self.tree.tag_configure('ongoing', background='#d4edda')
        self.tree.tag_configure('completed', background='#e2e3e5')
        self.tree.tag_configure('scheduled', background='#fff3cd')
        self.tree.tag_configure('cancelled', background='#f8d7da')
    
    def load_sessions(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        session = self.db.get_session()
        try:
            from database.models import ClassSession, Section, Course, Classroom
            
            query = session.query(ClassSession)
            
            status_filter = self.status_filter.get()
            if status_filter != "All":
                query = query.filter_by(status=status_filter)
            
            sessions = query.order_by(ClassSession.session_date.desc(), ClassSession.start_time.desc()).all()
            
            for s in sessions:
                section = session.query(Section).filter_by(section_id=s.section_id).first()
                course = session.query(Course).filter_by(course_id=section.course_id).first() if section else None
                classroom = session.query(Classroom).filter_by(classroom_id=section.classroom_id).first() if section else None
                
                self.tree.insert(
                    "", END,
                    iid=s.session_id,
                    values=(
                        s.session_id,
                        f"{course.course_code} - {course.course_name}" if course else "N/A",
                        section.section_number if section else "N/A",
                        classroom.classroom_number if classroom else "N/A",
                        s.session_date,
                        s.start_time,
                        s.end_time,
                        s.status
                    ),
                    tags=(s.status,)
                )
        finally:
            session.close()
    
    def create_session(self):
        create_window = Toplevel(self.root)
        create_window.title("Create Class Session")
        create_window.geometry("500x500")
        
        Label(create_window, text="Create New Session", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(create_window)
        frame.pack(pady=20)
        
        Label(frame, text="Section:").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        section_var = StringVar()
        sections = self.get_sections()
        section_combo = ttk.Combobox(frame, textvariable=section_var, values=sections, width=35)
        section_combo.grid(row=0, column=1, padx=10, pady=10)
        
        Label(frame, text="Date (YYYY-MM-DD):").grid(row=1, column=0, sticky=W, padx=10, pady=10)
        date_entry = Entry(frame, width=37)
        date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))
        date_entry.grid(row=1, column=1, padx=10, pady=10)
        
        Label(frame, text="Start Time (HH:MM):").grid(row=2, column=0, sticky=W, padx=10, pady=10)
        start_entry = Entry(frame, width=37)
        start_entry.insert(0, "08:00")
        start_entry.grid(row=2, column=1, padx=10, pady=10)
        
        Label(frame, text="Duration (minutes):").grid(row=3, column=0, sticky=W, padx=10, pady=10)
        duration_entry = Entry(frame, width=37)
        duration_entry.insert(0, "90")
        duration_entry.grid(row=3, column=1, padx=10, pady=10)
        
        def save():
            section = section_var.get()
            date = date_entry.get()
            start_time = start_entry.get()
            duration = duration_entry.get()
            
            if not section or not date or not start_time or not duration:
                messagebox.showerror("Error", "All fields are required!")
                return
            
            try:
                section_id = int(section.split("ID: ")[1].split(")")[0])
                duration_int = int(duration)
                
                start_dt = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M")
                end_dt = start_dt + timedelta(minutes=duration_int)
                end_time = end_dt.strftime("%H:%M")
                
                session_id = self.db.create_session(section_id, date, start_time, end_time)
                
                # Auto-enroll all students from this section
                enrolled = self.db.get_enrolled_students(section_id)
                student_ids = [s.student_id for s in enrolled]
                
                if len(student_ids) == 0:
                    messagebox.showwarning("Warning", 
                        f"Session {session_id} created but NO students enrolled in this section!\n\n"
                        "Go to Courses page to enroll students in sections.")
                else:
                    self.db.init_attendance(session_id, student_ids)
                    messagebox.showinfo("Success", 
                        f"Session {session_id} created successfully!\n"
                        f"{len(student_ids)} students enrolled and ready for attendance.")
                create_window.destroy()
                self.load_sessions()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create session: {e}")
        
        Button(create_window, text="Create", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(create_window, text="Cancel", command=create_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def auto_generate_week(self):
        gen_window = Toplevel(self.root)
        gen_window.title("Auto-Generate Sessions")
        gen_window.geometry("500x400")
        
        Label(gen_window, text="Auto-Generate Weekly Sessions", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(gen_window)
        frame.pack(pady=20)
        
        Label(frame, text="Start Date (YYYY-MM-DD):").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        start_date_entry = Entry(frame, width=30)
        start_date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))
        start_date_entry.grid(row=0, column=1, padx=10, pady=10)
        
        Label(frame, text="Number of Weeks:").grid(row=1, column=0, sticky=W, padx=10, pady=10)
        weeks_entry = Entry(frame, width=30)
        weeks_entry.insert(0, "1")
        weeks_entry.grid(row=1, column=1, padx=10, pady=10)
        
        Label(frame, text="Section (optional):").grid(row=2, column=0, sticky=W, padx=10, pady=10)
        section_var = StringVar()
        sections = ["All Sections"] + self.get_sections()
        section_combo = ttk.Combobox(frame, textvariable=section_var, values=sections, width=28)
        section_combo.current(0)
        section_combo.grid(row=2, column=1, padx=10, pady=10)
        
        result_text = Text(gen_window, height=8, width=60)
        result_text.pack(pady=10)
        
        def generate():
            try:
                start_date = datetime.strptime(start_date_entry.get(), '%Y-%m-%d')
                num_weeks = int(weeks_entry.get())
                selected_section = section_var.get()
                
                db_session = self.db.get_session()
                from database.models import Section
                
                if selected_section == "All Sections":
                    sections_to_process = db_session.query(Section).all()
                else:
                    section_id = int(selected_section.split("ID: ")[1].split(")")[0])
                    sections_to_process = db_session.query(Section).filter_by(section_id=section_id).all()
                
                created_count = 0
                result_text.delete(1.0, END)
                
                days_map = {
                    'STT': [6, 1, 3],  # Sunday=6, Tuesday=1, Thursday=3
                    'MW': [0, 2]       # Monday=0, Wednesday=2
                }
                
                for week in range(num_weeks):
                    week_start = start_date + timedelta(weeks=week)
                    
                    for section in sections_to_process:
                        schedule_days = days_map.get(section.schedule_type, [])
                        
                        for day in range(7):
                            current_date = week_start + timedelta(days=day)
                            weekday = current_date.weekday()
                            
                            if weekday in schedule_days:
                                session_date = current_date.strftime('%Y-%m-%d')
                                start_time = section.start_time
                                
                                start_dt = datetime.combine(current_date, datetime.strptime(start_time, '%H:%M').time())
                                end_dt = start_dt + timedelta(minutes=section.duration_minutes)
                                end_time = end_dt.strftime('%H:%M')
                                
                                try:
                                    session_id = self.db.create_session(section.section_id, session_date, start_time, end_time)
                                    
                                    enrolled = self.db.get_enrolled_students(section.section_id)
                                    student_ids = [s.student_id for s in enrolled]
                                    self.db.init_attendance(session_id, student_ids)
                                    
                                    created_count += 1
                                    result_text.insert(END, f"✓ Created session {session_id} for {session_date}\n")
                                except:
                                    result_text.insert(END, f"⚠ Skipped {session_date} (already exists)\n")
                
                db_session.close()
                
                result_text.insert(END, f"\n✓ Created {created_count} sessions total\n")
                messagebox.showinfo("Success", f"Generated {created_count} sessions!")
                self.load_sessions()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to generate sessions: {e}")
        
        Button(gen_window, text="Generate", command=generate, bg="#27ae60", fg="white", width=15).pack(pady=5)
        Button(gen_window, text="Close", command=gen_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def delete_session(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a session to delete!")
            return
        
        session_id = int(selection[0])
        
        confirm = messagebox.askyesno("Confirm", f"Delete session {session_id}?\n\nThis will also delete all attendance records!")
        
        if confirm:
            try:
                db_session = self.db.get_session()
                from database.models import ClassSession
                
                session_obj = db_session.query(ClassSession).filter_by(session_id=session_id).first()
                if session_obj:
                    db_session.delete(session_obj)
                    db_session.commit()
                
                db_session.close()
                
                messagebox.showinfo("Success", "Session deleted successfully!")
                self.load_sessions()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete session: {e}")
    
    def get_sections(self):
        session = self.db.get_session()
        try:
            from database.models import Section, Course
            sections = session.query(Section).all()
            
            result = []
            for s in sections:
                course = session.query(Course).filter_by(course_id=s.course_id).first()
                if course:
                    result.append(f"{course.course_code} - Section {s.section_number} (ID: {s.section_id})")
            
            return result
        finally:
            session.close()