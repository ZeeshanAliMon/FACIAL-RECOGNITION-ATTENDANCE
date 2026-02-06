import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox
from database.manager import DatabaseManager

class CoursesPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Courses & Sections Management")
        self.root.geometry("1200x700")
        
        self.db = DatabaseManager()
        
        self.setup_ui()
        self.load_courses()
    
    def setup_ui(self):
        title = Label(self.root, text="Courses & Sections Management", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)
        
        Button(button_frame, text="Add Course", command=self.add_course, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Add Section", command=self.add_section, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh", command=self.load_courses, bg="#95a5a6", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back", command=self.root.destroy, bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)
        
        paned = PanedWindow(self.root, orient=HORIZONTAL)
        paned.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        left_frame = Frame(paned)
        paned.add(left_frame, width=500)
        
        Label(left_frame, text="Courses", font=("Arial", 14, "bold")).pack(pady=5)
        
        tree_frame = Frame(left_frame)
        tree_frame.pack(fill=BOTH, expand=True)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.courses_tree = ttk.Treeview(tree_frame, yscrollcommand=scrollbar.set, 
                                        columns=("Code", "Name"), show="headings")
        self.courses_tree.pack(fill=BOTH, expand=True)
        self.courses_tree.bind('<<TreeviewSelect>>', self.on_course_select)
        
        scrollbar.config(command=self.courses_tree.yview)
        
        self.courses_tree.heading("Code", text="Course Code")
        self.courses_tree.heading("Name", text="Course Name")
        
        right_frame = Frame(paned)
        paned.add(right_frame, width=650)
        
        Label(right_frame, text="Sections", font=("Arial", 14, "bold")).pack(pady=5)
        
        sections_frame = Frame(right_frame)
        sections_frame.pack(fill=BOTH, expand=True)
        
        sections_scrollbar = Scrollbar(sections_frame)
        sections_scrollbar.pack(side=RIGHT, fill=Y)
        
        self.sections_tree = ttk.Treeview(sections_frame, yscrollcommand=sections_scrollbar.set,
                                         columns=("Sec#", "Classroom", "Schedule", "Time", "Duration"),
                                         show="headings")
        self.sections_tree.pack(fill=BOTH, expand=True)
        
        sections_scrollbar.config(command=self.sections_tree.yview)
        
        self.sections_tree.heading("Sec#", text="Section")
        self.sections_tree.heading("Classroom", text="Classroom")
        self.sections_tree.heading("Schedule", text="Schedule")
        self.sections_tree.heading("Time", text="Start Time")
        self.sections_tree.heading("Duration", text="Duration (min)")
    
    def load_courses(self):
        for item in self.courses_tree.get_children():
            self.courses_tree.delete(item)
        
        session = self.db.get_session()
        try:
            from database.models import Course
            courses = session.query(Course).all()
            
            for course in courses:
                self.courses_tree.insert("", END, iid=course.course_id,
                                        values=(course.course_code, course.course_name))
        finally:
            session.close()
    
    def on_course_select(self, event):
        selection = self.courses_tree.selection()
        if not selection:
            return
        
        course_id = int(selection[0])
        self.load_sections(course_id)
    
    def load_sections(self, course_id):
        for item in self.sections_tree.get_children():
            self.sections_tree.delete(item)
        
        session = self.db.get_session()
        try:
            from database.models import Section, Classroom
            sections = session.query(Section).filter_by(course_id=course_id).all()
            
            for section in sections:
                classroom = session.query(Classroom).filter_by(classroom_id=section.classroom_id).first()
                classroom_num = classroom.classroom_number if classroom else "N/A"
                
                self.sections_tree.insert("", END,
                                         values=(section.section_number,
                                                classroom_num,
                                                section.schedule_type,
                                                section.start_time,
                                                section.duration_minutes))
        finally:
            session.close()
    
    def add_course(self):
        add_window = Toplevel(self.root)
        add_window.title("Add New Course")
        add_window.geometry("400x250")
        
        Label(add_window, text="Add New Course", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(add_window)
        frame.pack(pady=20)
        
        Label(frame, text="Course Code:").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        code_entry = Entry(frame, width=30)
        code_entry.grid(row=0, column=1, padx=10, pady=10)
        
        Label(frame, text="Course Name:").grid(row=1, column=0, sticky=W, padx=10, pady=10)
        name_entry = Entry(frame, width=30)
        name_entry.grid(row=1, column=1, padx=10, pady=10)
        
        def save():
            code = code_entry.get()
            name = name_entry.get()
            
            if not code or not name:
                messagebox.showerror("Error", "All fields are required!")
                return
            
            try:
                session = self.db.get_session()
                from database.models import Course
                course = Course(course_code=code, course_name=name)
                session.add(course)
                session.commit()
                session.close()
                
                messagebox.showinfo("Success", "Course added successfully!")
                add_window.destroy()
                self.load_courses()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add course: {e}")
        
        Button(add_window, text="Save", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(add_window, text="Cancel", command=add_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def add_section(self):
        selection = self.courses_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a course first!")
            return
        
        course_id = int(selection[0])
        
        add_window = Toplevel(self.root)
        add_window.title("Add New Section")
        add_window.geometry("450x450")
        
        Label(add_window, text="Add New Section", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(add_window)
        frame.pack(pady=20)
        
        Label(frame, text="Section Number:").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        section_entry = Entry(frame, width=30)
        section_entry.grid(row=0, column=1, padx=10, pady=10)
        
        Label(frame, text="Classroom:").grid(row=1, column=0, sticky=W, padx=10, pady=10)
        classroom_var = StringVar()
        classrooms = self.get_classrooms()
        classroom_combo = ttk.Combobox(frame, textvariable=classroom_var, values=classrooms, width=28)
        classroom_combo.grid(row=1, column=1, padx=10, pady=10)
        
        Label(frame, text="Schedule Type:").grid(row=2, column=0, sticky=W, padx=10, pady=10)
        schedule_var = StringVar(value="STT")
        ttk.Combobox(frame, textvariable=schedule_var, values=["STT", "MW"], width=28).grid(row=2, column=1, padx=10, pady=10)
        
        Label(frame, text="Start Time (HH:MM):").grid(row=3, column=0, sticky=W, padx=10, pady=10)
        time_entry = Entry(frame, width=30)
        time_entry.insert(0, "08:00")
        time_entry.grid(row=3, column=1, padx=10, pady=10)
        
        Label(frame, text="Duration (minutes):").grid(row=4, column=0, sticky=W, padx=10, pady=10)
        duration_entry = Entry(frame, width=30)
        duration_entry.insert(0, "90")
        duration_entry.grid(row=4, column=1, padx=10, pady=10)
        
        def save():
            section_num = section_entry.get()
            classroom = classroom_var.get()
            schedule = schedule_var.get()
            time = time_entry.get()
            duration = duration_entry.get()
            
            if not section_num or not classroom or not time or not duration:
                messagebox.showerror("Error", "All fields are required!")
                return
            
            try:
                classroom_id = int(classroom.split("ID: ")[1].split(")")[0])
                
                session = self.db.get_session()
                from database.models import Section
                new_section = Section(
                    course_id=course_id,
                    classroom_id=classroom_id,
                    section_number=int(section_num),
                    schedule_type=schedule,
                    start_time=time,
                    duration_minutes=int(duration)
                )
                session.add(new_section)
                session.commit()
                session.close()
                
                messagebox.showinfo("Success", "Section added successfully!")
                add_window.destroy()
                self.load_sections(course_id)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add section: {e}")
        
        Button(add_window, text="Save", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(add_window, text="Cancel", command=add_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def get_classrooms(self):
        session = self.db.get_session()
        try:
            from database.models import Classroom
            classrooms = session.query(Classroom).all()
            return [f"{c.classroom_number} (ID: {c.classroom_id})" for c in classrooms]
        finally:
            session.close()