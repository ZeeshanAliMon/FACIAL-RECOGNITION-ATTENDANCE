import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox, filedialog
from database.manager import DatabaseManager
import cv2
import numpy as np
from PIL import Image, ImageTk
from core.detection.face_detector import FaceDetector
from core.recognition.face_recognizer_openvino import FaceRecognizer
import pandas as pd


class StudentsPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Students Management")
        self.root.geometry("1000x700")

        self.db = DatabaseManager()
        self.face_detector = FaceDetector()
        self.recognizer = FaceRecognizer()

        self.setup_ui()
        self.load_students()

    def setup_ui(self):
        title = Label(self.root, text="Students Management", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)

        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)

        Button(button_frame, text="Add Student",      command=self.add_student,    bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Import from File", command=self.import_students, bg="#8e44ad", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Add Face Images",  command=self.add_face_images, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Delete Selected",  command=self.delete_student,  bg="#e74c3c", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh",          command=self.load_students,   bg="#95a5a6", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back",             command=self.root.destroy,    bg="gray",    fg="white", width=15).pack(side=LEFT, padx=5)

        tree_frame = Frame(self.root)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        self.tree = ttk.Treeview(tree_frame, yscrollcommand=scrollbar.set,
                                  columns=("ID", "Name", "Email", "Embeddings"),
                                  show="headings", selectmode="extended")
        self.tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)

        self.tree.heading("ID",         text="University ID")
        self.tree.heading("Name",       text="Name")
        self.tree.heading("Email",      text="Email")
        self.tree.heading("Embeddings", text="Face Registered")

        self.tree.column("ID",         width=150)
        self.tree.column("Name",       width=250)
        self.tree.column("Email",      width=300)
        self.tree.column("Embeddings", width=150)

        self.tree.tag_configure('no_face',  background='#ffcccc')
        self.tree.tag_configure('has_face', background='#ccffcc')

    def load_students(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for student in self.db.get_all_students():
            # key is university_id string
            has_embedding = student.university_id in self.recognizer.embeddings_db
            status = "✔ Yes" if has_embedding else "✘ No"
            tag    = 'has_face' if has_embedding else 'no_face'
            self.tree.insert("", END, iid=student.student_id,
                             values=(student.university_id, student.student_name,
                                     student.email or "N/A", status),
                             tags=(tag,))

    # ─────────────────────────── ADD STUDENT ───────────────────────────

    def add_student(self):
        win = Toplevel(self.root)
        win.title("Add New Student")
        win.geometry("400x300")

        Label(win, text="Add New Student", font=("Arial", 14, "bold")).pack(pady=10)

        frame = Frame(win)
        frame.pack(pady=20)

        Label(frame, text="University ID:").grid(row=0, column=0, sticky=W, padx=10, pady=10)
        uni_id_entry = Entry(frame, width=30)
        uni_id_entry.grid(row=0, column=1, padx=10, pady=10)

        Label(frame, text="Name:").grid(row=1, column=0, sticky=W, padx=10, pady=10)
        name_entry = Entry(frame, width=30)
        name_entry.grid(row=1, column=1, padx=10, pady=10)

        Label(frame, text="Email:").grid(row=2, column=0, sticky=W, padx=10, pady=10)
        email_entry = Entry(frame, width=30)
        email_entry.grid(row=2, column=1, padx=10, pady=10)

        def save():
            uni_id = uni_id_entry.get().strip()
            name   = name_entry.get().strip()
            email  = email_entry.get().strip()
            if not uni_id or not name:
                messagebox.showerror("Error", "University ID and Name are required!", parent=win)
                return
            try:
                self.db.add_student(uni_id, name, email if email else None)
                messagebox.showinfo("Success", f"{name} added!", parent=win)
                uni_id_entry.delete(0, END)
                name_entry.delete(0, END)
                email_entry.delete(0, END)
                self.load_students()
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}", parent=win)

        Button(win, text="Save",  command=save,        bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(win, text="Close", command=win.destroy, bg="gray",    fg="white", width=15).pack()

    # ─────────────────────────── IMPORT STUDENTS ───────────────────────────

    def import_students(self):
        filepath = filedialog.askopenfilename(
            title="Select file",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not filepath:
            return
        try:
            df = pd.read_csv(filepath) if filepath.endswith('.csv') else pd.read_excel(filepath)
            df.columns = df.columns.str.strip().str.lower()

            if 'university_id' not in df.columns or 'student_name' not in df.columns:
                messagebox.showerror("Error",
                    "File must have columns: university_id, student_name\nOptional: email")
                return

            success = skipped = 0
            for _, row in df.iterrows():
                try:
                    email = None
                    if 'email' in df.columns:
                        val = row['email']
                        if not pd.isna(val) and str(val).strip().lower() not in ('', 'nan', 'none'):
                            email = str(val).strip()
                    self.db.add_student(
                        str(row['university_id']).strip(),
                        str(row['student_name']).strip(),
                        email
                    )
                    success += 1
                except Exception:
                    skipped += 1

            messagebox.showinfo("Import Complete", f"Imported: {success} | Skipped (duplicate): {skipped}")
            self.load_students()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read file: {e}")

    # ─────────────────────────── ADD FACE IMAGES ───────────────────────────

    def add_face_images(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a student first!")
            return

        student_id = int(selection[0])
        student = self.db.get_student(student_id=student_id)
        if not student:
            return

        self.add_face_images_for_student(student.student_id, student.student_name, student.university_id)

    def add_face_images_for_student(self, student_id, student_name, university_id):
        win = Toplevel(self.root)
        win.title("Add Face Images")
        win.geometry("400x250")

        Label(win, text=f"Add Face Images for {student_name}", font=("Arial", 14, "bold")).pack(pady=20)
        Label(win, text="Choose method:", font=("Arial", 12)).pack(pady=10)

        Button(win, text="Select Images from Folder",
               command=lambda: self.select_images_from_folder(student_id, student_name, university_id, win),
               bg="#3498db", fg="white", width=30, height=2).pack(pady=10)

        Button(win, text="Capture from Webcam",
               command=lambda: self.capture_from_webcam(student_id, student_name, university_id, win),
               bg="#27ae60", fg="white", width=30, height=2).pack(pady=10)

        Button(win, text="Cancel", command=win.destroy, bg="gray", fg="white", width=15).pack(pady=10)

    def select_images_from_folder(self, student_id, student_name, university_id, parent_window):
        filepaths = filedialog.askopenfilenames(
            title=f"Select face images for {student_name}",
            filetypes=[("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*")]
        )
        if not filepaths:
            return

        parent_window.destroy()

        embeddings = []
        failed = 0
        for filepath in filepaths:
            img = cv2.imread(filepath, cv2.IMREAD_COLOR)
            if img is None:
                failed += 1
                continue
            # Handle RGBA PNGs or grayscale
            if img.ndim == 2:
                img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            elif img.shape[2] == 4:
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            faces = self.face_detector.detect(img)
            if not faces:
                failed += 1
                continue
            x1, y1, x2, y2 = faces[0]
            face_crop = img[y1:y2, x1:x2]
            if face_crop.size == 0:
                failed += 1
                continue
            emb = self.recognizer.get_embedding(face_crop)
            if emb is not None:
                embeddings.append(emb)
            else:
                failed += 1

        if not embeddings:
            messagebox.showerror("Error", "No valid faces found in selected images!")
            return

        # Save embeddings directly — do NOT call add_person() which would
        # treat embeddings as crops and run get_embedding() on them again
        best = self.recognizer._select_best_embeddings(embeddings, n=self.recognizer.max_embeddings)
        self.recognizer.embeddings_db[university_id] = best
        self.recognizer.save_embeddings()

        msg = f"Added {len(embeddings)} embeddings for {student_name}!"
        if failed:
            msg += f"\n({failed} images skipped — no face detected)"
        messagebox.showinfo("Success", msg)
        self.load_students()

    def capture_from_webcam(self, student_id, student_name, university_id, parent_window):
        parent_window.destroy()

        capture_window = Toplevel(self.root)
        capture_window.title(f"Capture Face - {student_name}")
        capture_window.geometry("900x750")

        Label(capture_window, text=f"Capturing faces for: {student_name}",
              font=("Arial", 16, "bold"), bg="#3498db", fg="white").pack(fill=X, pady=5)
        Label(capture_window, text="Look at camera | Press SPACE to capture | ESC to finish",
              font=("Arial", 12), bg="#ecf0f1").pack(fill=X, pady=5)

        video_label = Label(capture_window, bg="black")
        video_label.pack(fill=BOTH, expand=True, padx=10, pady=10)

        status_frame = Frame(capture_window, bg="#ecf0f1")
        status_frame.pack(fill=X, padx=10, pady=5)

        target_count = 10

        captured_label = Label(status_frame, text=f"Captured: 0/{target_count}",
                                font=("Arial", 14, "bold"), bg="#ecf0f1")
        captured_label.pack(side=LEFT, padx=10)

        quality_label = Label(status_frame, text="Quality: --",
                               font=("Arial", 12), bg="#ecf0f1")
        quality_label.pack(side=LEFT, padx=10)

        progress = ttk.Progressbar(capture_window, length=880, mode='determinate', maximum=target_count)
        progress.pack(padx=10, pady=5)

        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        embeddings     = []
        captured_count = [0]
        quality_status = [""]

        def update_frame():
            if captured_count[0] >= target_count:
                return

            ret, frame = cap.read()
            if not ret:
                capture_window.after(30, update_frame)
                return

            faces = self.face_detector.detect(frame)
            h_frame, w_frame = frame.shape[:2]
            quality_ok  = False
            quality_msg = ""
            color       = (0, 0, 255)

            if not faces:
                quality_msg = "No face detected"
            else:
                x1, y1, x2, y2 = faces[0]
                face_width  = x2 - x1
                face_center_x = (x1 + x2) / 2
                face_center_y = (y1 + y2) / 2
                offset_x = abs(face_center_x - w_frame / 2)
                offset_y = abs(face_center_y - h_frame / 2)

                if face_width < w_frame * 0.10:
                    quality_msg = "TOO FAR - Move closer"
                elif face_width > w_frame * 0.70:
                    quality_msg = "TOO CLOSE - Move back"
                elif offset_x >= w_frame * 0.25:
                    quality_msg = "CENTER YOUR FACE (left/right)"
                    color = (255, 165, 0)
                elif offset_y >= h_frame * 0.25:
                    quality_msg = "CENTER YOUR FACE (up/down)"
                    color = (255, 165, 0)
                else:
                    quality_msg = "GOOD - Press SPACE"
                    color       = (0, 255, 0)
                    quality_ok  = True

                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)

            quality_status[0] = quality_msg
            quality_label.config(text=f"Quality: {quality_msg}",
                                  fg="green" if quality_ok else "red")

            cv2.putText(frame, quality_msg, (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
            cv2.putText(frame, f"Captured: {captured_count[0]}/{target_count}",
                        (20, h_frame - 20), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            img = img.resize((880, 580))
            imgtk = ImageTk.PhotoImage(image=img)
            video_label.imgtk = imgtk
            video_label.configure(image=imgtk)

            capture_window.current_frame  = frame
            capture_window.current_faces  = faces
            capture_window.current_quality_ok = quality_ok

            capture_window.after(30, update_frame)

        def on_key(event):
            if event.keysym == 'space':
                if not getattr(capture_window, 'current_quality_ok', False):
                    messagebox.showwarning("Poor Quality",
                                           f"Cannot capture: {quality_status[0]}\nPlease adjust your position.",
                                           parent=capture_window)
                    return

                faces = getattr(capture_window, 'current_faces', [])
                if not faces:
                    return

                frame = capture_window.current_frame
                x1, y1, x2, y2 = faces[0]
                face_crop = frame[y1:y2, x1:x2]

                if face_crop.size == 0:
                    return

                emb = self.recognizer.get_embedding(face_crop)
                if emb is None:
                    messagebox.showwarning("Error", "Failed to extract embedding. Try again.",
                                           parent=capture_window)
                    return

                norm = np.linalg.norm(emb)
                if not (0.9 < norm < 1.1):
                    messagebox.showwarning("Poor Quality", "Embedding quality check failed. Try again.",
                                           parent=capture_window)
                    return

                embeddings.append(emb)
                captured_count[0] += 1
                captured_label.config(text=f"Captured: {captured_count[0]}/{target_count}")
                progress['value'] = captured_count[0]
                video_label.config(bg="green")
                capture_window.after(100, lambda: video_label.config(bg="black"))

                if captured_count[0] >= target_count:
                    capture_window.after(500, finish_capture)

            elif event.keysym == 'Escape':
                if captured_count[0] > 0:
                    finish_capture()
                else:
                    cap.release()
                    capture_window.destroy()

        def finish_capture():
            cap.release()

            if len(embeddings) < 3:
                messagebox.showwarning("Insufficient Data",
                                       f"Only {len(embeddings)} photos captured.\n"
                                       "Need at least 3 for good accuracy.",
                                       parent=capture_window)
                capture_window.destroy()
                return

            # store as list keyed by university_id string
            self.recognizer.embeddings_db[university_id] = embeddings
            self.recognizer.save_embeddings()

            messagebox.showinfo("Success",
                                f"Successfully enrolled {student_name}!\n"
                                f"Captured {len(embeddings)} face images.",
                                parent=capture_window)
            capture_window.destroy()
            self.load_students()

        capture_window.bind('<Key>', on_key)
        capture_window.protocol("WM_DELETE_WINDOW", lambda: (cap.release(), capture_window.destroy()))
        update_frame()

    # ─────────────────────────── DELETE STUDENT ───────────────────────────

    def delete_student(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one student!")
            return

        if not messagebox.askyesno("Confirm Delete",
                f"Delete {len(selection)} student(s) permanently?\nThis cannot be undone."):
            return

        deleted = failed = 0
        for item in selection:
            student_id = int(item)
            try:
                student = self.db.get_student(student_id=student_id)
                if student and student.university_id in self.recognizer.embeddings_db:
                    del self.recognizer.embeddings_db[student.university_id]
                self.db.delete_student(student_id)
                deleted += 1
            except Exception:
                failed += 1

        if deleted > 0:
            self.recognizer.save_embeddings()

        messagebox.showinfo("Done", f"Deleted: {deleted} | Failed: {failed}")
        self.load_students()