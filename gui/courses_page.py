import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from database.manager import DatabaseManager


class CoursesPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Courses & Sections Management")
        self.root.geometry("1500x800")
        self.db = DatabaseManager()
        self.current_section_id = None
        self.current_course_id = None
        self.setup_ui()
        self.load_courses()

    def setup_ui(self):
        title = Label(self.root, text="Courses & Sections Management",
                      font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)

        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)

        Button(button_frame, text="Add Course",      command=self.add_course,       bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Add Section",     command=self.add_section,      bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Edit Section",    command=self.edit_section,     bg="#2980b9", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Delete Section",  command=self.delete_section,   bg="#e74c3c", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Enroll Students", command=self.enroll_students,  bg="#e67e22", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Import Courses",  command=self.import_courses,   bg="#8e44ad", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Import Sections", command=self.import_sections,  bg="#16a085", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Delete Course",   command=self.delete_course,    bg="#c0392b", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh",         command=self.load_courses,     bg="#95a5a6", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back",            command=self.root.destroy,     bg="gray",    fg="white", width=15).pack(side=LEFT, padx=5)

        main_paned = PanedWindow(self.root, orient=HORIZONTAL)
        main_paned.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # --- LEFT: Courses ---
        left_frame = Frame(main_paned)
        main_paned.add(left_frame, width=350)
        Label(left_frame, text="Courses", font=("Arial", 14, "bold")).pack(pady=5)

        cf = Frame(left_frame)
        cf.pack(fill=BOTH, expand=True)
        csb = Scrollbar(cf)
        csb.pack(side=RIGHT, fill=Y)

        self.courses_tree = ttk.Treeview(cf, yscrollcommand=csb.set,
                                         columns=("Code", "Name"), show="headings")
        self.courses_tree.pack(fill=BOTH, expand=True)
        self.courses_tree.bind('<<TreeviewSelect>>', self.on_course_select)
        csb.config(command=self.courses_tree.yview)

        self.courses_tree.heading("Code", text="Course Code")
        self.courses_tree.heading("Name", text="Course Name")
        self.courses_tree.column("Code", width=100)
        self.courses_tree.column("Name", width=220)

        # --- MIDDLE: Sections ---
        mid_frame = Frame(main_paned)
        main_paned.add(mid_frame, width=620)
        Label(mid_frame, text="Sections", font=("Arial", 14, "bold")).pack(pady=5)

        sf = Frame(mid_frame)
        sf.pack(fill=BOTH, expand=True)
        ssb = Scrollbar(sf)
        ssb.pack(side=RIGHT, fill=Y)

        self.sections_tree = ttk.Treeview(sf, yscrollcommand=ssb.set,
                                          columns=("Sec#", "Classroom", "Schedule", "Time", "Duration", "Enrolled", "Instructor"),
                                          show="headings")
        self.sections_tree.pack(fill=BOTH, expand=True)
        self.sections_tree.bind('<<TreeviewSelect>>', self.on_section_select)
        ssb.config(command=self.sections_tree.yview)

        self.sections_tree.heading("Sec#",       text="Section")
        self.sections_tree.heading("Classroom",  text="Classroom")
        self.sections_tree.heading("Schedule",   text="Schedule")
        self.sections_tree.heading("Time",       text="Start Time")
        self.sections_tree.heading("Duration",   text="Duration(min)")
        self.sections_tree.heading("Enrolled",   text="Enrolled")
        self.sections_tree.heading("Instructor", text="Instructor Email")

        self.sections_tree.column("Sec#",       width=60)
        self.sections_tree.column("Classroom",  width=80)
        self.sections_tree.column("Schedule",   width=70)
        self.sections_tree.column("Time",       width=80)
        self.sections_tree.column("Duration",   width=90)
        self.sections_tree.column("Enrolled",   width=80)
        self.sections_tree.column("Instructor", width=160)

        # --- RIGHT: Enrolled Students ---
        right_frame = Frame(main_paned)
        main_paned.add(right_frame, width=450)
        Label(right_frame, text="Enrolled Students", font=("Arial", 14, "bold")).pack(pady=5)

        ef = Frame(right_frame)
        ef.pack(fill=BOTH, expand=True)
        esb = Scrollbar(ef)
        esb.pack(side=RIGHT, fill=Y)

        self.enrolled_tree = ttk.Treeview(ef, yscrollcommand=esb.set,
                                          columns=("ID", "Name"), show="headings")
        self.enrolled_tree.pack(fill=BOTH, expand=True)
        esb.config(command=self.enrolled_tree.yview)

        self.enrolled_tree.heading("ID",   text="University ID")
        self.enrolled_tree.heading("Name", text="Student Name")
        self.enrolled_tree.column("ID",   width=150)
        self.enrolled_tree.column("Name", width=250)

    # ─────────────────────────── LOAD ───────────────────────────

    def load_courses(self):
        for item in self.courses_tree.get_children():
            self.courses_tree.delete(item)
        session = self.db.get_session()
        try:
            from database.models import Course
            for course in session.query(Course).order_by(Course.course_code).all():
                self.courses_tree.insert("", END, iid=course.course_id,
                                         values=(course.course_code, course.course_name))
        finally:
            session.close()

    def on_course_select(self, event):
        selection = self.courses_tree.selection()
        if not selection:
            return
        self.current_course_id = int(selection[0])
        self.load_sections(self.current_course_id)

    def load_sections(self, course_id):
        for item in self.sections_tree.get_children():
            self.sections_tree.delete(item)
        for item in self.enrolled_tree.get_children():
            self.enrolled_tree.delete(item)
        self.current_section_id = None

        session = self.db.get_session()
        try:
            from database.models import Section, Classroom, Enrollment
            for section in session.query(Section).filter_by(course_id=course_id).order_by(Section.section_number).all():
                classroom = session.query(Classroom).filter_by(classroom_id=section.classroom_id).first()
                enrolled_count = session.query(Enrollment).filter_by(section_id=section.section_id).count()
                self.sections_tree.insert("", END, iid=section.section_id,
                                          values=(
                                              section.section_number,
                                              classroom.classroom_number if classroom else "N/A",
                                              section.schedule_type or 'STT',
                                              section.start_time,
                                              section.duration_minutes,
                                              enrolled_count,
                                              section.instructor_email or ''
                                          ))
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
        for student in self.db.get_enrolled_students(section_id):
            self.enrolled_tree.insert("", END, values=(student.university_id, student.student_name))

    # ─────────────────────────── ADD COURSE ───────────────────────────

    def add_course(self):
        win = Toplevel(self.root)
        win.title("Add New Course")
        win.geometry("400x220")
        win.resizable(False, False)
        Label(win, text="Add New Course", font=("Arial", 14, "bold")).pack(pady=10)

        frame = Frame(win)
        frame.pack(pady=10)

        Label(frame, text="Course Code:").grid(row=0, column=0, sticky=W, padx=10, pady=8)
        code_entry = Entry(frame, width=30)
        code_entry.grid(row=0, column=1, padx=10, pady=8)

        Label(frame, text="Course Name:").grid(row=1, column=0, sticky=W, padx=10, pady=8)
        name_entry = Entry(frame, width=30)
        name_entry.grid(row=1, column=1, padx=10, pady=8)

        def save():
            code = code_entry.get().strip()
            name = name_entry.get().strip()
            if not code or not name:
                messagebox.showerror("Error", "Both fields are required!", parent=win)
                return
            try:
                s = self.db.get_session()
                from database.models import Course
                s.add(Course(course_code=code, course_name=name))
                s.commit()
                s.close()
                messagebox.showinfo("Success", "Course added!", parent=win)
                code_entry.delete(0, END)
                name_entry.delete(0, END)
                self.load_courses()
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}", parent=win)

        Button(win, text="Save",  command=save,        bg="#27ae60", fg="white", width=15).pack(pady=8)
        Button(win, text="Close", command=win.destroy, bg="gray",    fg="white", width=15).pack()

    # ─────────────────────────── DELETE COURSE ───────────────────────────

    def delete_course(self):
        if not self.current_course_id:
            messagebox.showwarning("Warning", "Please select a course first!")
            return
        if not messagebox.askyesno("Confirm",
                "Delete this course?\nThis will also delete all its sections, sessions and attendance records!"):
            return
        try:
            s = self.db.get_session()
            from database.models import Course
            course = s.query(Course).filter_by(course_id=self.current_course_id).first()
            if course:
                s.delete(course)
                s.commit()
            s.close()
            self.current_course_id = None
            self.current_section_id = None
            messagebox.showinfo("Success", "Course deleted!")
            self.load_courses()
            for item in self.sections_tree.get_children():
                self.sections_tree.delete(item)
            for item in self.enrolled_tree.get_children():
                self.enrolled_tree.delete(item)
        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")

    # ─────────────────────────── ADD SECTION ───────────────────────────

    def add_section(self):
        if not self.current_course_id:
            messagebox.showwarning("Warning", "Please select a course first!")
            return

        win = Toplevel(self.root)
        win.title("Add New Section")
        win.geometry("450x490")
        win.resizable(False, False)
        Label(win, text="Add New Section", font=("Arial", 14, "bold")).pack(pady=10)

        frame = Frame(win)
        frame.pack(pady=10)

        Label(frame, text="Section Number:").grid(   row=0, column=0, sticky=W, padx=10, pady=8)
        section_entry = Entry(frame, width=30)
        section_entry.grid(row=0, column=1, padx=10, pady=8)

        Label(frame, text="Classroom:").grid(         row=1, column=0, sticky=W, padx=10, pady=8)
        classroom_var = StringVar()
        ttk.Combobox(frame, textvariable=classroom_var, values=self.get_classrooms(),
                     width=28).grid(row=1, column=1, padx=10, pady=8)

        Label(frame, text="Schedule Type:").grid(     row=2, column=0, sticky=W, padx=10, pady=8)
        schedule_var = StringVar(value="STT")
        ttk.Combobox(frame, textvariable=schedule_var, values=["STT", "MW"],
                     width=28, state="readonly").grid(row=2, column=1, padx=10, pady=8)

        Label(frame, text="Start Time (HH:MM):").grid(row=3, column=0, sticky=W, padx=10, pady=8)
        time_entry = Entry(frame, width=30)
        time_entry.insert(0, "08:00")
        time_entry.grid(row=3, column=1, padx=10, pady=8)

        Label(frame, text="Duration (minutes):").grid(row=4, column=0, sticky=W, padx=10, pady=8)
        duration_entry = Entry(frame, width=30)
        duration_entry.insert(0, "90")
        duration_entry.grid(row=4, column=1, padx=10, pady=8)

        Label(frame, text="Instructor Email:").grid(  row=5, column=0, sticky=W, padx=10, pady=8)
        email_entry = Entry(frame, width=30)
        email_entry.grid(row=5, column=1, padx=10, pady=8)

        def save():
            sec_num  = section_entry.get().strip()
            classroom = classroom_var.get()
            schedule  = schedule_var.get()
            time_val  = time_entry.get().strip()
            duration  = duration_entry.get().strip()
            email     = email_entry.get().strip() or None

            if not sec_num or not classroom or not schedule or not time_val or not duration:
                messagebox.showerror("Error", "All fields except Instructor Email are required!", parent=win)
                return
            try:
                classroom_id = int(classroom.split("ID: ")[1].split(")")[0])
                s = self.db.get_session()
                from database.models import Section
                s.add(Section(
                    course_id=self.current_course_id,
                    classroom_id=classroom_id,
                    section_number=int(sec_num),
                    schedule_type=schedule,
                    start_time=time_val,
                    duration_minutes=int(duration),
                    instructor_email=email
                ))
                s.commit()
                s.close()
                messagebox.showinfo("Success", "Section added!", parent=win)
                section_entry.delete(0, END)
                email_entry.delete(0, END)
                self.load_sections(self.current_course_id)
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}", parent=win)

        Button(win, text="Save",  command=save,        bg="#27ae60", fg="white", width=15).pack(pady=8)
        Button(win, text="Close", command=win.destroy, bg="gray",    fg="white", width=15).pack()

    # ─────────────────────────── EDIT SECTION ───────────────────────────

    def edit_section(self):
        if not self.current_section_id:
            messagebox.showwarning("Warning", "Please select a section first!")
            return

        s = self.db.get_session()
        try:
            from database.models import Section
            section = s.query(Section).filter_by(section_id=self.current_section_id).first()
            if not section:
                messagebox.showerror("Error", "Section not found!")
                return
            # snapshot values before closing session
            sec_num      = section.section_number
            classroom_id = section.classroom_id
            schedule     = section.schedule_type or 'STT'
            start_time   = section.start_time
            duration     = section.duration_minutes
            email        = section.instructor_email or ''
        finally:
            s.close()

        win = Toplevel(self.root)
        win.title("Edit Section")
        win.geometry("450x490")
        win.resizable(False, False)
        Label(win, text="Edit Section", font=("Arial", 14, "bold")).pack(pady=10)

        frame = Frame(win)
        frame.pack(pady=10)

        Label(frame, text="Section Number:").grid(    row=0, column=0, sticky=W, padx=10, pady=8)
        section_entry = Entry(frame, width=30)
        section_entry.insert(0, str(sec_num))
        section_entry.grid(row=0, column=1, padx=10, pady=8)

        Label(frame, text="Classroom:").grid(          row=1, column=0, sticky=W, padx=10, pady=8)
        classroom_var = StringVar()
        classrooms = self.get_classrooms()
        classroom_combo = ttk.Combobox(frame, textvariable=classroom_var, values=classrooms, width=28)
        classroom_combo.grid(row=1, column=1, padx=10, pady=8)
        # pre-select current classroom
        for c in classrooms:
            if f"ID: {classroom_id})" in c:
                classroom_var.set(c)
                break

        Label(frame, text="Schedule Type:").grid(      row=2, column=0, sticky=W, padx=10, pady=8)
        schedule_var = StringVar(value=schedule)
        ttk.Combobox(frame, textvariable=schedule_var, values=["STT", "MW"],
                     width=28, state="readonly").grid(row=2, column=1, padx=10, pady=8)

        Label(frame, text="Start Time (HH:MM):").grid( row=3, column=0, sticky=W, padx=10, pady=8)
        time_entry = Entry(frame, width=30)
        time_entry.insert(0, start_time)
        time_entry.grid(row=3, column=1, padx=10, pady=8)

        Label(frame, text="Duration (minutes):").grid( row=4, column=0, sticky=W, padx=10, pady=8)
        duration_entry = Entry(frame, width=30)
        duration_entry.insert(0, str(duration))
        duration_entry.grid(row=4, column=1, padx=10, pady=8)

        Label(frame, text="Instructor Email:").grid(   row=5, column=0, sticky=W, padx=10, pady=8)
        email_entry = Entry(frame, width=30)
        email_entry.insert(0, email)
        email_entry.grid(row=5, column=1, padx=10, pady=8)

        def save():
            sec_num_new  = section_entry.get().strip()
            classroom    = classroom_var.get()
            schedule_new = schedule_var.get()
            time_val     = time_entry.get().strip()
            dur_val      = duration_entry.get().strip()
            email_val    = email_entry.get().strip() or None

            if not sec_num_new or not classroom or not schedule_new or not time_val or not dur_val:
                messagebox.showerror("Error", "All fields except Instructor Email are required!", parent=win)
                return
            try:
                new_classroom_id = int(classroom.split("ID: ")[1].split(")")[0])
                s = self.db.get_session()
                from database.models import Section
                sec = s.query(Section).filter_by(section_id=self.current_section_id).first()
                if sec:
                    sec.section_number  = int(sec_num_new)
                    sec.classroom_id    = new_classroom_id
                    sec.schedule_type   = schedule_new
                    sec.start_time      = time_val
                    sec.duration_minutes = int(dur_val)
                    sec.instructor_email = email_val
                    s.commit()
                s.close()
                messagebox.showinfo("Success", "Section updated!", parent=win)
                win.destroy()
                self.load_sections(self.current_course_id)
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}", parent=win)

        Button(win, text="Save",   command=save,        bg="#27ae60", fg="white", width=15).pack(pady=8)
        Button(win, text="Cancel", command=win.destroy, bg="gray",    fg="white", width=15).pack()

    # ─────────────────────────── DELETE SECTION ───────────────────────────

    def delete_section(self):
        if not self.current_section_id:
            messagebox.showwarning("Warning", "Please select a section first!")
            return
        if not messagebox.askyesno("Confirm",
                "Delete this section?\nThis will also delete all sessions and attendance records for it!"):
            return
        try:
            s = self.db.get_session()
            from database.models import Section
            sec = s.query(Section).filter_by(section_id=self.current_section_id).first()
            if sec:
                s.delete(sec)
                s.commit()
            s.close()
            self.current_section_id = None
            messagebox.showinfo("Success", "Section deleted!")
            self.load_sections(self.current_course_id)
        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")

    # ─────────────────────────── IMPORT COURSES ───────────────────────────

    def import_courses(self):
        """
        Required columns: course_code, course_name
        """
        filepath = filedialog.askopenfilename(
            title="Select Courses File",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")]
        )
        if not filepath:
            return
        try:
            import pandas as pd
            df = pd.read_csv(filepath) if filepath.endswith('.csv') else pd.read_excel(filepath)
            df.columns = df.columns.str.strip().str.lower()

            if 'course_code' not in df.columns or 'course_name' not in df.columns:
                messagebox.showerror("Error", "File must have columns: course_code, course_name")
                return

            success = skipped = 0
            s = self.db.get_session()
            from database.models import Course

            for _, row in df.iterrows():
                try:
                    s.add(Course(
                        course_code=str(row['course_code']).strip(),
                        course_name=str(row['course_name']).strip()
                    ))
                    s.commit()
                    success += 1
                except Exception:
                    s.rollback()
                    skipped += 1

            s.close()
            messagebox.showinfo("Done", f"Imported: {success} | Skipped (duplicates): {skipped}")
            self.load_courses()
        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")

    # ─────────────────────────── IMPORT SECTIONS ───────────────────────────

    def import_sections(self):
        """
        Required columns: course_code, section_number, classroom_number, schedule_type, start_time, duration_minutes
        Optional columns: instructor_email
        schedule_type must be STT or MW
        """
        filepath = filedialog.askopenfilename(
            title="Select Sections File",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")]
        )
        if not filepath:
            return
        try:
            import pandas as pd
            df = pd.read_csv(filepath) if filepath.endswith('.csv') else pd.read_excel(filepath)
            df.columns = df.columns.str.strip().str.lower()

            required = {'course_code', 'section_number', 'classroom_number', 'schedule_type', 'start_time', 'duration_minutes'}
            missing = required - set(df.columns)
            if missing:
                messagebox.showerror("Error",
                    f"File missing columns: {', '.join(sorted(missing))}\n\n"
                    "Required: course_code, section_number, classroom_number,\n"
                    "          schedule_type, start_time, duration_minutes\n"
                    "Optional: instructor_email")
                return

            success = skipped = errors = 0
            error_details = []
            s = self.db.get_session()
            from database.models import Course, Classroom, Section

            for idx, row in df.iterrows():
                try:
                    course_code      = str(row['course_code']).strip()
                    classroom_number = str(row['classroom_number']).strip()
                    schedule         = str(row['schedule_type']).strip().upper()

                    if schedule not in ('STT', 'MW'):
                        error_details.append(f"Row {idx+2}: invalid schedule_type '{schedule}'")
                        errors += 1
                        continue

                    course = s.query(Course).filter_by(course_code=course_code).first()
                    if not course:
                        error_details.append(f"Row {idx+2}: course '{course_code}' not found")
                        errors += 1
                        continue

                    classroom = s.query(Classroom).filter_by(classroom_number=classroom_number).first()
                    if not classroom:
                        error_details.append(f"Row {idx+2}: classroom '{classroom_number}' not found")
                        errors += 1
                        continue

                    instructor_email = None
                    if 'instructor_email' in df.columns:
                        val = str(row['instructor_email']).strip()
                        if val and val.lower() not in ('nan', 'none', ''):
                            instructor_email = val

                    s.add(Section(
                        course_id=course.course_id,
                        classroom_id=classroom.classroom_id,
                        section_number=int(row['section_number']),
                        schedule_type=schedule,
                        start_time=self._parse_time(row['start_time']),
                        duration_minutes=int(row['duration_minutes']),
                        instructor_email=instructor_email
                    ))
                    s.commit()
                    success += 1
                except Exception:
                    s.rollback()
                    skipped += 1

            s.close()
            msg = f"Sections imported: {success} | Skipped (duplicates): {skipped}"
            if errors:
                msg += f" | Errors: {errors}\n\n" + "\n".join(error_details[:10])
            messagebox.showinfo("Done", msg)
            if self.current_course_id:
                self.load_sections(self.current_course_id)
        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")

    # ─────────────────────────── ENROLL STUDENTS ───────────────────────────

    def enroll_students(self):
        if not self.current_section_id:
            messagebox.showwarning("Warning", "Please select a section first!")
            return

        win = Toplevel(self.root)
        win.title("Enroll Students")
        win.geometry("600x620")
        Label(win, text="Enroll Students to Section", font=("Arial", 14, "bold")).pack(pady=10)

        frame = Frame(win)
        frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        Label(frame, text="Available Students:", font=("Arial", 11, "bold")).pack(anchor=W, pady=3)

        tf = Frame(frame)
        tf.pack(fill=BOTH, expand=True)
        sb = Scrollbar(tf)
        sb.pack(side=RIGHT, fill=Y)

        student_tree = ttk.Treeview(tf, yscrollcommand=sb.set,
                                    columns=("ID", "Name", "Status"),
                                    show="headings", selectmode='extended')
        student_tree.pack(fill=BOTH, expand=True)
        sb.config(command=student_tree.yview)

        student_tree.heading("ID",     text="University ID")
        student_tree.heading("Name",   text="Name")
        student_tree.heading("Status", text="Status")
        student_tree.column("ID",     width=150)
        student_tree.column("Name",   width=250)
        student_tree.column("Status", width=150)

        enrolled_ids = {s.student_id for s in self.db.get_enrolled_students(self.current_section_id)}
        all_students = self.db.get_all_students()

        for student in all_students:
            status = "✔ Enrolled" if student.student_id in enrolled_ids else "Not Enrolled"
            tag    = 'enrolled'    if student.student_id in enrolled_ids else 'not_enrolled'
            student_tree.insert("", END, iid=student.student_id,
                                values=(student.university_id, student.student_name, status),
                                tags=(tag,))

        student_tree.tag_configure('enrolled',     background='#ccffcc')
        student_tree.tag_configure('not_enrolled', background='#ffeecc')

        bf = Frame(win)
        bf.pack(fill=X, padx=10, pady=10)

        def enroll_selected():
            selection = student_tree.selection()
            if not selection:
                messagebox.showwarning("Warning", "Please select students!", parent=win)
                return
            ok = fail = 0
            for sid in selection:
                try:
                    self.db.enroll_student(int(sid), self.current_section_id)
                    ok += 1
                except Exception:
                    fail += 1
            messagebox.showinfo("Done", f"Enrolled: {ok} | Already enrolled: {fail}", parent=win)
            win.destroy()
            self.load_sections(self.current_course_id)
            self.load_enrolled_students(self.current_section_id)

        def enroll_all():
            not_enrolled = [s.student_id for s in all_students if s.student_id not in enrolled_ids]
            if not not_enrolled:
                messagebox.showinfo("Info", "All students already enrolled!", parent=win)
                return
            if messagebox.askyesno("Confirm", f"Enroll all {len(not_enrolled)} students?", parent=win):
                for sid in not_enrolled:
                    try:
                        self.db.enroll_student(sid, self.current_section_id)
                    except Exception:
                        pass
                messagebox.showinfo("Done", f"Enrolled {len(not_enrolled)} students!", parent=win)
                win.destroy()
                self.load_sections(self.current_course_id)
                self.load_enrolled_students(self.current_section_id)

        def unenroll_selected():
            selection = student_tree.selection()
            if not selection:
                messagebox.showwarning("Warning", "Please select students!", parent=win)
                return
            only_enrolled = [int(sid) for sid in selection if int(sid) in enrolled_ids]
            if not only_enrolled:
                messagebox.showinfo("Info", "None of the selected students are enrolled.", parent=win)
                return
            if not messagebox.askyesno("Confirm", f"Unenroll {len(only_enrolled)} students?", parent=win):
                return
            s = self.db.get_session()
            try:
                from database.models import Enrollment
                for sid in only_enrolled:
                    s.query(Enrollment).filter_by(
                        student_id=sid, section_id=self.current_section_id
                    ).delete()
                s.commit()
            except Exception as e:
                s.rollback()
                messagebox.showerror("Error", f"Failed: {e}", parent=win)
            finally:
                s.close()
            messagebox.showinfo("Done", f"Unenrolled {len(only_enrolled)} students!", parent=win)
            win.destroy()
            self.load_sections(self.current_course_id)
            self.load_enrolled_students(self.current_section_id)

        Button(bf, text="Enroll Selected",   command=enroll_selected,  bg="#27ae60", fg="white", width=16).pack(side=LEFT, padx=5)
        Button(bf, text="Enroll All",        command=enroll_all,       bg="#3498db", fg="white", width=16).pack(side=LEFT, padx=5)
        Button(bf, text="Unenroll Selected", command=unenroll_selected, bg="#e74c3c", fg="white", width=16).pack(side=LEFT, padx=5)
        Button(bf, text="Close",             command=win.destroy,      bg="gray",    fg="white", width=16).pack(side=LEFT, padx=5)

    # ─────────────────────────── HELPERS ───────────────────────────

    def get_classrooms(self):
        s = self.db.get_session()
        try:
            from database.models import Classroom
            return [f"{c.classroom_number} (ID: {c.classroom_id})"
                    for c in s.query(Classroom).order_by(Classroom.classroom_number).all()]
        finally:
            s.close()
    
    def _parse_time(self, val):
        """Normalize time value to HH:MM regardless of how Excel stored it."""
        import datetime as dt
        if isinstance(val, dt.time):
            return val.strftime('%H:%M')
        if isinstance(val, dt.datetime):
            return val.strftime('%H:%M')
        s = str(val).strip()
        # handle '08:00:00' → '08:00'
        if len(s) == 7 and s[2] == ':' and s[5] == ':':
            return s[:5]
        return s

    def _parse_date(self, val):
        """Normalize date value to YYYY-MM-DD regardless of how Excel stored it."""
        import datetime as dt
        if isinstance(val, (dt.datetime, dt.date)):
            return val.strftime('%Y-%m-%d')
        s = str(val).strip()
        # handle '2026-02-10 00:00:00'
        if ' ' in s:
            s = s.split(' ')[0]
        return s