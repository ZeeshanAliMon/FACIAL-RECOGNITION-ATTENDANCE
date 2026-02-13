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
        self.root.geometry("1400x800")
        
        self.db = DatabaseManager()
        self.current_section_id = None
        
        self.setup_ui()
        self.load_courses()
    
    def setup_ui(self):
        title = Label(self.root, text="Courses & Sections Management", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)
        
        Button(button_frame, text="Add Course", command=self.add_course, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Add Section", command=self.add_section, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Enroll Students", command=self.enroll_students, bg="#e67e22", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Import Courses", command=self.import_courses, bg="#8e44ad", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh", command=self.load_courses, bg="#95a5a6", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back", command=self.root.destroy, bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)
        
        main_paned = PanedWindow(self.root, orient=HORIZONTAL)
        main_paned.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        left_frame = Frame(main_paned)
        main_paned.add(left_frame, width=400)
        
        Label(left_frame, text="Courses", font=("Arial", 14, "bold")).pack(pady=5)
        
        courses_tree_frame = Frame(left_frame)
        courses_tree_frame.pack(fill=BOTH, expand=True)
        
        courses_scrollbar = Scrollbar(courses_tree_frame)
        courses_scrollbar.pack(side=RIGHT, fill=Y)
        
        self.courses_tree = ttk.Treeview(courses_tree_frame, yscrollcommand=courses_scrollbar.set,
                                        columns=("Code", "Name"), show="headings")
        self.courses_tree.pack(fill=BOTH, expand=True)
        self.courses_tree.bind('<<TreeviewSelect>>', self.on_course_select)
        
        courses_scrollbar.config(command=self.courses_tree.yview)
        
        self.courses_tree.heading("Code", text="Course Code")
        self.courses_tree.heading("Name", text="Course Name")
        
        middle_frame = Frame(main_paned)
        main_paned.add(middle_frame, width=500)
        
        Label(middle_frame, text="Sections", font=("Arial", 14, "bold")).pack(pady=5)
        
        sections_frame = Frame(middle_frame)
        sections_frame.pack(fill=BOTH, expand=True)
        
        sections_scrollbar = Scrollbar(sections_frame)
        sections_scrollbar.pack(side=RIGHT, fill=Y)
        
        self.sections_tree = ttk.Treeview(sections_frame, yscrollcommand=sections_scrollbar.set,
                                         columns=("Sec#", "Classroom", "Time", "Duration", "Enrolled"),
                                         show="headings")
        self.sections_tree.pack(fill=BOTH, expand=True)
        self.sections_tree.bind('<<TreeviewSelect>>', self.on_section_select)
        
        sections_scrollbar.config(command=self.sections_tree.yview)
        
        self.sections_tree.heading("Sec#", text="Section")
        self.sections_tree.heading("Classroom", text="Classroom")
        self.sections_tree.heading("Time", text="Start Time")
        self.sections_tree.heading("Duration", text="Duration (min)")
        self.sections_tree.heading("Enrolled", text="Enrolled Students")
        
        self.sections_tree.column("Sec#", width=60)
        self.sections_tree.column("Enrolled", width=130)
        
        right_frame = Frame(main_paned)
        main_paned.add(right_frame, width=450)
        
        Label(right_frame, text="Enrolled Students", font=("Arial", 14, "bold")).pack(pady=5)
        
        enrolled_frame = Frame(right_frame)
        enrolled_frame.pack(fill=BOTH, expand=True)
        
        enrolled_scrollbar = Scrollbar(enrolled_frame)
        enrolled_scrollbar.pack(side=RIGHT, fill=Y)
        
        self.enrolled_tree = ttk.Treeview(enrolled_frame, yscrollcommand=enrolled_scrollbar.set,
                                         columns=("ID", "Name"), show="headings")
        self.enrolled_tree.pack(fill=BOTH, expand=True)
        
        enrolled_scrollbar.config(command=self.enrolled_tree.yview)
        
        self.enrolled_tree.heading("ID", text="University ID")
        self.enrolled_tree.heading("Name", text="Student Name")
    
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
        self.load_sections(int(selection[0]))
    
    def load_sections(self, course_id):
        for item in self.sections_tree.get_children():
            self.sections_tree.delete(item)
        for item in self.enrolled_tree.get_children():
            self.enrolled_tree.delete(item)
        
        session = self.db.get_session()
        try:
            from database.models import Section, Classroom, Enrollment
            sections = session.query(Section).filter_by(course_id=course_id).all()
            
            for section in sections:
                classroom = session.query(Classroom).filter_by(classroom_id=section.classroom_id).first()
                classroom_num = classroom.classroom_number if classroom else "N/A"
                enrolled_count = session.query(Enrollment).filter_by(section_id=section.section_id).count()
                
                self.sections_tree.insert("", END, iid=section.section_id,
                                         values=(section.section_number,
                                                classroom_num,
                                                section.start_time,
                                                section.duration_minutes,
                                                f"{enrolled_count} students"))
        finally:
            session.close()
    
    def on_section_select(self, event):
        selection = self.sections_tree.selection()
        if not selection:
            return
        self.current_section_id = int(selection[0])
        self.load_enrolled_students(self.current_section_id)
    
    def load_enrolled_students(self, section_id):
        for item in self.enrolled_tree.get_children():
            self.enrolled_tree.delete(item)
        
        enrolled = self.db.get_enrolled_students(section_id)
        for student in enrolled:
            self.enrolled_tree.insert("", END, values=(student.university_id, student.student_name))
    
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
            code = code_entry.get().strip()
            name = name_entry.get().strip()
            
            if not code or not name:
                messagebox.showerror("Error", "All fields are required!", parent=add_window)
                return
            
            try:
                session = self.db.get_session()
                from database.models import Course
                course = Course(course_code=code, course_name=name)
                session.add(course)
                session.commit()
                session.close()
                
                messagebox.showinfo("Success", "Course added!", parent=add_window)
                code_entry.delete(0, END)
                name_entry.delete(0, END)
                self.load_courses()
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}", parent=add_window)
        
        Button(add_window, text="Save", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(add_window, text="Close", command=add_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def add_section(self):
        selection = self.courses_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a course first!")
            return
        
        course_id = int(selection[0])
        
        add_window = Toplevel(self.root)
        add_window.title("Add New Section")
        add_window.geometry("450x380")
        
        Label(add_window, text="Add New Section", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(add_window)
        frame.pack(pady=20)
        
        Label(frame, text="Section Number:").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        section_entry = Entry(frame, width=30)
        section_entry.grid(row=0, column=1, padx=10, pady=10)
        
        Label(frame, text="Classroom:").grid(row=1, column=0, sticky=W, padx=10, pady=10)
        classroom_var = StringVar()
        classrooms = self.get_classrooms()
        ttk.Combobox(frame, textvariable=classroom_var, values=classrooms, width=28).grid(row=1, column=1, padx=10, pady=10)
        
        Label(frame, text="Start Time (HH:MM):").grid(row=2, column=0, sticky=W, padx=10, pady=10)
        time_entry = Entry(frame, width=30)
        time_entry.insert(0, "08:00")
        time_entry.grid(row=2, column=1, padx=10, pady=10)
        
        Label(frame, text="Duration (minutes):").grid(row=3, column=0, sticky=W, padx=10, pady=10)
        duration_entry = Entry(frame, width=30)
        duration_entry.insert(0, "90")
        duration_entry.grid(row=3, column=1, padx=10, pady=10)
        
        def save():
            section_num = section_entry.get().strip()
            classroom = classroom_var.get()
            time = time_entry.get().strip()
            duration = duration_entry.get().strip()
            
            if not section_num or not classroom or not time or not duration:
                messagebox.showerror("Error", "All fields are required!", parent=add_window)
                return
            
            try:
                classroom_id = int(classroom.split("ID: ")[1].split(")")[0])
                
                session = self.db.get_session()
                from database.models import Section
                new_section = Section(
                    course_id=course_id,
                    classroom_id=classroom_id,
                    section_number=int(section_num),
                    start_time=time,
                    duration_minutes=int(duration)
                )
                session.add(new_section)
                session.commit()
                session.close()
                
                messagebox.showinfo("Success", "Section added!", parent=add_window)
                section_entry.delete(0, END)
                self.load_sections(course_id)
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}", parent=add_window)
        
        Button(add_window, text="Save", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(add_window, text="Close", command=add_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def import_courses(self):
        from tkinter import filedialog
        import pandas as pd
        
        filepath = filedialog.askopenfilename(
            title="Select file",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")]
        )
        
        if not filepath:
            return
        
        try:
            df = pd.read_csv(filepath) if filepath.endswith('.csv') else pd.read_excel(filepath)
            df.columns = df.columns.str.lower()
            
            if 'course_code' not in df.columns or 'course_name' not in df.columns:
                messagebox.showerror("Error", "File must have: course_code, course_name")
                return
            
            success = skipped = 0
            session = self.db.get_session()
            from database.models import Course
            
            for _, row in df.iterrows():
                try:
                    course = Course(
                        course_code=str(row['course_code']).strip(),
                        course_name=str(row['course_name']).strip()
                    )
                    session.add(course)
                    session.commit()
                    success += 1
                except Exception:
                    session.rollback()
                    skipped += 1
            
            session.close()
            messagebox.showinfo("Done", f"Imported: {success} | Skipped: {skipped}")
            self.load_courses()
        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")
    
    def enroll_students(self):
        if not self.current_section_id:
            messagebox.showwarning("Warning", "Please select a section first!")
            return
        
        enroll_window = Toplevel(self.root)
        enroll_window.title("Enroll Students")
        enroll_window.geometry("600x600")
        
        Label(enroll_window, text="Enroll Students to Section", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(enroll_window)
        frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        Label(frame, text="Available Students:", font=("Arial", 12, "bold")).pack(anchor=W, pady=5)
        
        tree_frame = Frame(frame)
        tree_frame.pack(fill=BOTH, expand=True)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        student_tree = ttk.Treeview(tree_frame, yscrollcommand=scrollbar.set,
                                    columns=("ID", "Name", "Status"), show="headings",
                                    selectmode='extended')
        student_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=student_tree.yview)
        
        student_tree.heading("ID", text="University ID")
        student_tree.heading("Name", text="Name")
        student_tree.heading("Status", text="Status")
        
        student_tree.column("ID", width=150)
        student_tree.column("Name", width=250)
        student_tree.column("Status", width=150)
        
        enrolled_ids = {s.student_id for s in self.db.get_enrolled_students(self.current_section_id)}
        all_students = self.db.get_all_students()
        
        for student in all_students:
            status = "✔ Enrolled" if student.student_id in enrolled_ids else "Not Enrolled"
            tag = 'enrolled' if student.student_id in enrolled_ids else 'not_enrolled'
            student_tree.insert("", END, iid=student.student_id,
                              values=(student.university_id, student.student_name, status),
                              tags=(tag,))
        
        student_tree.tag_configure('enrolled', background='#ccffcc')
        student_tree.tag_configure('not_enrolled', background='#ffeecc')
        
        button_frame = Frame(enroll_window)
        button_frame.pack(fill=X, padx=10, pady=10)
        
        def enroll_selected():
            selection = student_tree.selection()
            if not selection:
                messagebox.showwarning("Warning", "Please select students!", parent=enroll_window)
                return
            
            enrolled_count = skipped = 0
            for student_id in selection:
                try:
                    self.db.enroll_student(int(student_id), self.current_section_id)
                    enrolled_count += 1
                except Exception:
                    skipped += 1
            
            messagebox.showinfo("Success", f"Enrolled: {enrolled_count} | Already enrolled: {skipped}", parent=enroll_window)
            enroll_window.destroy()
            self.load_sections(self.courses_tree.selection()[0])
            self.load_enrolled_students(self.current_section_id)
        
        def enroll_all():
            not_enrolled = [s.student_id for s in all_students if s.student_id not in enrolled_ids]
            if not not_enrolled:
                messagebox.showinfo("Info", "All students already enrolled!", parent=enroll_window)
                return
            
            if messagebox.askyesno("Confirm", f"Enroll all {len(not_enrolled)} students?", parent=enroll_window):
                for student_id in not_enrolled:
                    try:
                        self.db.enroll_student(student_id, self.current_section_id)
                    except Exception:
                        pass
                
                messagebox.showinfo("Success", f"Enrolled {len(not_enrolled)} students!", parent=enroll_window)
                enroll_window.destroy()
                self.load_sections(self.courses_tree.selection()[0])
                self.load_enrolled_students(self.current_section_id)
        
        Button(button_frame, text="Enroll Selected", command=enroll_selected,
               bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Enroll All", command=enroll_all,
               bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Close", command=enroll_window.destroy,
               bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)
    
    def get_classrooms(self):
        session = self.db.get_session()
        try:
            from database.models import Classroom
            classrooms = session.query(Classroom).all()
            return [f"{c.classroom_number} (ID: {c.classroom_id})" for c in classrooms]
        finally:
            session.close()