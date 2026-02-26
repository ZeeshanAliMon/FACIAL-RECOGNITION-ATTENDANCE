import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox, filedialog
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
        Button(button_frame, text="Import Sessions", command=self.import_sessions, bg="#8e44ad", fg="white", width=15).pack(side=LEFT, padx=5)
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
            tree_frame, yscrollcommand=scrollbar.set,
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

                self.tree.insert("", END, iid=s.session_id,
                                 values=(s.session_id,
                                         f"{course.course_code} - {course.course_name}" if course else "N/A",
                                         section.section_number if section else "N/A",
                                         classroom.classroom_number if classroom else "N/A",
                                         s.session_date, s.start_time, s.end_time, s.status),
                                 tags=(s.status,))
        finally:
            session.close()

    def create_session(self):
        create_window = Toplevel(self.root)
        create_window.title("Create Class Session")
        create_window.geometry("500x420")
        Label(create_window, text="Create New Session", font=("Arial", 14, "bold")).pack(pady=10)

        frame = Frame(create_window)
        frame.pack(pady=20)

        Label(frame, text="Section:").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        section_var = StringVar()
        sections = self.get_sections()
        ttk.Combobox(frame, textvariable=section_var, values=sections, width=35).grid(row=0, column=1, padx=10, pady=10)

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

                enrolled = self.db.get_enrolled_students(section_id)
                student_ids = [s.student_id for s in enrolled]

                if not student_ids:
                    messagebox.showwarning("Warning",
                        f"Session {session_id} created but NO students enrolled in this section!")
                else:
                    self.db.init_attendance(session_id, student_ids)
                    messagebox.showinfo("Success",
                        f"Session {session_id} created!\n{len(student_ids)} students ready for attendance.")

                create_window.destroy()
                self.load_sessions()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create session: {e}")

        Button(create_window, text="Create", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(create_window, text="Cancel", command=create_window.destroy, bg="gray", fg="white", width=15).pack()

    def import_sessions(self):
        """Import sessions from Excel/CSV.
        Required columns: course_code, section_number, session_date, start_time, duration_minutes
        Optional: status (defaults to 'scheduled')

        Example rows:
        course_code | section_number | session_date | start_time | duration_minutes
        CS101       | 1              | 2026-03-01   | 08:00      | 90
        """
        filepath = filedialog.askopenfilename(
            title="Select Sessions File",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")]
        )
        if not filepath:
            return

        try:
            import pandas as pd
            df = pd.read_csv(filepath) if filepath.endswith('.csv') else pd.read_excel(filepath)
            df.columns = df.columns.str.strip().str.lower()

            required = {'course_code', 'section_number', 'session_date', 'start_time', 'duration_minutes'}
            missing = required - set(df.columns)
            if missing:
                messagebox.showerror("Error",
                    f"File missing columns: {', '.join(missing)}\n\n"
                    "Required: course_code, section_number, session_date, start_time, duration_minutes")
                return

            success = skipped = errors = 0
            db_session = self.db.get_session()
            from database.models import Course, Section

            for _, row in df.iterrows():
                try:
                    course_code = str(row['course_code']).strip()
                    section_number = int(row['section_number'])
                    session_date = self._parse_date(row['session_date'])
                    datetime.strptime(session_date, '%Y-%m-%d')  # still validate format
                    start_time = self._parse_time(row['start_time'])
                    duration = int(row['duration_minutes'])

                    # Validate date format
                    datetime.strptime(session_date, '%Y-%m-%d')

                    course = db_session.query(Course).filter_by(course_code=course_code).first()
                    if not course:
                        errors += 1
                        continue

                    section = db_session.query(Section).filter_by(
                        course_id=course.course_id,
                        section_number=section_number
                    ).first()
                    if not section:
                        errors += 1
                        continue

                    start_dt = datetime.strptime(f"{session_date} {start_time}", "%Y-%m-%d %H:%M")
                    end_time = (start_dt + timedelta(minutes=duration)).strftime("%H:%M")

                    session_id = self.db.create_session(section.section_id, session_date, start_time, end_time)

                    enrolled = self.db.get_enrolled_students(section.section_id)
                    student_ids = [s.student_id for s in enrolled]
                    if student_ids:
                        self.db.init_attendance(session_id, student_ids)

                    success += 1
                except Exception:
                    db_session.rollback()
                    skipped += 1

            db_session.close()
            msg = f"Sessions imported: {success} | Skipped (duplicates): {skipped}"
            if errors:
                msg += f" | Errors (course/section not found or bad date): {errors}"
            messagebox.showinfo("Done", msg)
            self.load_sessions()

        except Exception as e:
            messagebox.showerror("Error", f"Failed: {e}")

    def delete_session(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a session to delete!")
            return

        session_id = int(selection[0])
        if messagebox.askyesno("Confirm", f"Delete session {session_id}?\nThis will also delete all attendance records!"):
            try:
                db_session = self.db.get_session()
                from database.models import ClassSession
                session_obj = db_session.query(ClassSession).filter_by(session_id=session_id).first()
                if session_obj:
                    db_session.delete(session_obj)
                    db_session.commit()
                db_session.close()
                messagebox.showinfo("Success", "Session deleted!")
                self.load_sessions()
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}")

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