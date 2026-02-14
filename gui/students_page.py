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
        
        Button(button_frame, text="Add Student", command=self.add_student, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Import from File", command=self.import_students, bg="#8e44ad", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Add Face Images", command=self.add_face_images, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Delete Selected", command=self.delete_student, bg="#e74c3c", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh", command=self.load_students, bg="#95a5a6", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back", command=self.root.destroy, bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)

        tree_frame = Frame(self.root)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree = ttk.Treeview(tree_frame, yscrollcommand=scrollbar.set,
                                  columns=("ID", "Name", "Email", "Embeddings"),
                                  show="headings", selectmode="extended")
        self.tree.pack(fill=BOTH, expand=True)
        
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading("ID", text="University ID")
        self.tree.heading("Name", text="Name")
        self.tree.heading("Email", text="Email")
        self.tree.heading("Embeddings", text="Face Registered")
        
        self.tree.column("ID", width=150)
        self.tree.column("Name", width=250)
        self.tree.column("Email", width=300)
        self.tree.column("Embeddings", width=150)
        
        self.tree.tag_configure('no_face', background='#ffcccc')
        self.tree.tag_configure('has_face', background='#ccffcc')
    
    def load_students(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        students = self.db.get_all_students()
        
        for student in students:
            has_embedding = student.student_id in self.recognizer.embeddings_db
            status = "✔ Yes" if has_embedding else "✘ No"
            tag = 'has_face' if has_embedding else 'no_face'
            
            self.tree.insert("", END,
                           iid=student.student_id,
                           values=(student.university_id, student.student_name, student.email or "N/A", status),
                           tags=(tag,))
    
    def add_student(self):
        add_window = Toplevel(self.root)
        add_window.title("Add New Student")
        add_window.geometry("400x350")
        
        Label(add_window, text="Add New Student", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame = Frame(add_window)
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
            name = name_entry.get().strip()
            email = email_entry.get().strip()
            
            if not uni_id or not name:
                messagebox.showerror("Error", "University ID and Name are required!", parent=add_window)
                return
            
            try:
                student_id = self.db.add_student(uni_id, name, email if email else None)
                messagebox.showinfo("Success", f"{name} added successfully!", parent=add_window)
                uni_id_entry.delete(0, END)
                name_entry.delete(0, END)
                email_entry.delete(0, END)
                self.load_students()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add student: {e}", parent=add_window)
        
        Button(add_window, text="Save", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(add_window, text="Close", command=add_window.destroy, bg="gray", fg="white", width=15).pack()
    
    def import_students(self):
        filepath = filedialog.askopenfilename(
            title="Select file",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if not filepath:
            return
        
        try:
            if filepath.endswith('.csv'):
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath)
            
            required_cols = {'university_id', 'student_name'}
            if not required_cols.issubset(set(df.columns.str.lower())):
                messagebox.showerror("Error", 
                    "File must have columns: university_id, student_name\n"
                    "Optional: email")
                return
            
            df.columns = df.columns.str.lower()
            
            success = 0
            failed = 0
            skipped = 0
            
            for _, row in df.iterrows():
                try:
                    email = row.get('email', None)
                    if pd.isna(email):
                        email = None
                    self.db.add_student(
                        str(row['university_id']).strip(),
                        str(row['student_name']).strip(),
                        email
                    )
                    success += 1
                except Exception:
                    skipped += 1
            
            messagebox.showinfo("Import Complete",
                f"Imported: {success}\nSkipped (duplicate): {skipped}\nFailed: {failed}")
            self.load_students()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read file: {e}")
    
    def add_face_images(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a student first!")
            return
        
        student_id = int(selection[0])
        student = self.db.get_student(student_id=student_id)
        
        if not student:
            return
        
        self.add_face_images_for_student(student_id, student.student_name)
    
    def add_face_images_for_student(self, student_id, student_name):
        choice_window = Toplevel(self.root)
        choice_window.title("Add Face Images")
        choice_window.geometry("400x250")
        
        Label(choice_window, text=f"Add Face Images for {student_name}", font=("Arial", 14, "bold")).pack(pady=20)
        Label(choice_window, text="Choose method:", font=("Arial", 12)).pack(pady=10)
        
        Button(choice_window, text="Select Images from Folder",
               command=lambda: self.select_images_from_folder(student_id, student_name, choice_window),
               bg="#3498db", fg="white", width=30, height=2).pack(pady=10)
        
        Button(choice_window, text="Capture from Webcam",
               command=lambda: self.capture_from_webcam(student_id, student_name, choice_window),
               bg="#27ae60", fg="white", width=30, height=2).pack(pady=10)
        
        Button(choice_window, text="Cancel", command=choice_window.destroy,
               bg="gray", fg="white", width=15).pack(pady=10)
    
    def select_images_from_folder(self, student_id, student_name, parent_window):
        filepaths = filedialog.askopenfilenames(
            title=f"Select face images for {student_name}",
            filetypes=[("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*")]
        )
        
        if not filepaths:
            return
        
        parent_window.destroy()
        
        embeddings = []
        valid_count = 0
        
        for filepath in filepaths:
            img = cv2.imread(filepath)
            if img is None:
                continue
            
            faces = self.face_detector.detect(img)
            if not faces:
                continue
            
            x1, y1, x2, y2 = faces[0]
            face_crop = img[y1:y2, x1:x2]
            
            if face_crop.size == 0:
                continue
            
            embedding = self.recognizer.get_embedding(face_crop)
            if embedding is not None:
                embeddings.append(embedding)
                valid_count += 1
        
        if valid_count == 0:
            messagebox.showerror("Error", "No valid faces found in selected images!")
            return
        
        import numpy as np
        avg_embedding = np.mean(embeddings, axis=0)
        avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
        
        self.recognizer.embeddings_db[student_id] = avg_embedding
        self.recognizer.save_embeddings()
        
        messagebox.showinfo("Success", f"Added {valid_count} face images for {student_name}!")
        self.load_students()
    
    def capture_from_webcam(self, student_id, student_name, parent_window):
        parent_window.destroy()
        
        capture_window = Toplevel(self.root)
        capture_window.title(f"Capture Face - {student_name}")
        capture_window.geometry("900x750")
        
        # Header with instructions
        header = Label(capture_window, 
                    text=f"Capturing faces for: {student_name}", 
                    font=("Arial", 16, "bold"),
                    bg="#3498db", fg="white")
        header.pack(fill=X, pady=5)
        
        instructions = Label(capture_window,
                            text="Look at camera | Press SPACE to capture | ESC to finish",
                            font=("Arial", 12),
                            bg="#ecf0f1")
        instructions.pack(fill=X, pady=5)
        
        # Video display
        video_label = Label(capture_window, bg="black")
        video_label.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        # Status bar
        status_frame = Frame(capture_window, bg="#ecf0f1")
        status_frame.pack(fill=X, padx=10, pady=5)
        
        captured_label = Label(status_frame, 
                            text="Captured: 0/15", 
                            font=("Arial", 14, "bold"),
                            bg="#ecf0f1")
        captured_label.pack(side=LEFT, padx=10)
        
        quality_label = Label(status_frame,
                            text="Quality: --",
                            font=("Arial", 12),
                            bg="#ecf0f1")
        quality_label.pack(side=LEFT, padx=10)
        
        # Progress bar
        from tkinter import ttk
        progress = ttk.Progressbar(capture_window, length=880, mode='determinate', maximum=15)
        progress.pack(padx=10, pady=5)
        
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        embeddings = []
        captured_count = [0]
        target_count = 15
        
        quality_status = [""]  # For displaying quality feedback
        
        def update_frame():
            if captured_count[0] >= target_count:
                return
            
            ret, frame = cap.read()
            if not ret:
                return
            
            # Detect faces
            faces = self.face_detector.detect(frame)
            
            # Quality checks
            h_frame, w_frame = frame.shape[:2]
            quality_ok = False
            quality_msg = ""
            
            if not faces:
                quality_msg = "No face detected"
                color = (0, 0, 255)
            else:
                x1, y1, x2, y2 = faces[0]
                
                # Calculate face metrics
                face_width = x2 - x1
                face_height = y2 - y1
                face_area = face_width * face_height
                frame_area = w_frame * h_frame
                face_ratio = face_area / frame_area
                
                face_center_x = (x1 + x2) / 2
                face_center_y = (y1 + y2) / 2
                frame_center_x = w_frame / 2
                frame_center_y = h_frame / 2
                
                offset_x = abs(face_center_x - frame_center_x)
                offset_y = abs(face_center_y - frame_center_y)
                
                # Quality criteria
                size_ok = face_width > w_frame * 0.20  # Face at least 20% of frame width
                centered_x = offset_x < w_frame * 0.25
                centered_y = offset_y < h_frame * 0.25
                not_too_close = face_width < w_frame * 0.70  # Not too close
                
                # Check all criteria
                if not size_ok:
                    quality_msg = "TOO FAR - Move closer"
                    color = (0, 0, 255)
                elif not not_too_close:
                    quality_msg = "TOO CLOSE - Move back"
                    color = (0, 0, 255)
                elif not centered_x:
                    quality_msg = "CENTER YOUR FACE (left/right)"
                    color = (255, 165, 0)
                elif not centered_y:
                    quality_msg = "CENTER YOUR FACE (up/down)"
                    color = (255, 165, 0)
                else:
                    quality_msg = "GOOD - Press SPACE"
                    color = (0, 255, 0)
                    quality_ok = True
                
                # Draw face box
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
                
                # Draw center guides
                cv2.line(frame, (int(frame_center_x), 0), 
                        (int(frame_center_x), h_frame), (255, 255, 255), 1)
                cv2.line(frame, (0, int(frame_center_y)), 
                        (w_frame, int(frame_center_y)), (255, 255, 255), 1)
            
            # Display quality message
            quality_status[0] = quality_msg
            quality_label.config(
                text=f"Quality: {quality_msg}",
                fg="green" if quality_ok else "red"
            )
            
            # Draw on frame
            cv2.putText(frame, quality_msg, (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
            
            cv2.putText(frame, f"Captured: {captured_count[0]}/{target_count}", 
                    (20, h_frame - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            
            # Convert and display
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            img = img.resize((880, 580))
            imgtk = ImageTk.PhotoImage(image=img)
            
            video_label.imgtk = imgtk
            video_label.configure(image=imgtk)
            
            # Store for capture
            capture_window.frame = frame
            capture_window.faces = faces
            capture_window.quality_ok = quality_ok
            
            if captured_count[0] < target_count:
                capture_window.after(30, update_frame)
        
        def on_key(event):
            if event.keysym == 'space':
                # Check if we have a good quality face
                if not hasattr(capture_window, 'quality_ok') or not capture_window.quality_ok:
                    messagebox.showwarning("Poor Quality", 
                                        f"Cannot capture: {quality_status[0]}\n\n"
                                        "Please adjust your position.",
                                        parent=capture_window)
                    return
                
                if hasattr(capture_window, 'faces') and capture_window.faces:
                    frame = capture_window.frame
                    x1, y1, x2, y2 = capture_window.faces[0]
                    
                    face_crop = frame[y1:y2, x1:x2]
                    
                    if face_crop.size > 0:
                        # Get embedding
                        embedding = self.recognizer.get_embedding(face_crop)
                        
                        if embedding is not None:
                            # Verify embedding quality (self-consistency check)
                            norm = np.linalg.norm(embedding)
                            if norm > 0.9 and norm < 1.1:  # Should be ~1.0 after L2 normalization
                                embeddings.append(embedding)
                                captured_count[0] += 1
                                
                                # Update UI
                                captured_label.config(text=f"Captured: {captured_count[0]}/{target_count}")
                                progress['value'] = captured_count[0]
                                
                                # Flash green
                                video_label.config(bg="green")
                                capture_window.after(100, lambda: video_label.config(bg="black"))
                                
                                if captured_count[0] >= target_count:
                                    capture_window.after(500, finish_capture)
                            else:
                                messagebox.showwarning("Poor Quality",
                                                    "Embedding quality check failed. Try again.",
                                                    parent=capture_window)
                        else:
                            messagebox.showwarning("Error",
                                                "Failed to extract embedding. Try again.",
                                                parent=capture_window)
            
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
            
            # Average embeddings
            import numpy as np
            avg_embedding = np.mean(embeddings, axis=0)
            avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
            
            # Save
            self.recognizer.embeddings_db[student_id] = avg_embedding
            self.recognizer.save_embeddings()
            
            messagebox.showinfo("Success",
                            f"Successfully enrolled {student_name}!\n"
                            f"Captured {len(embeddings)} high-quality face images.",
                            parent=capture_window)
            
            capture_window.destroy()
            self.load_students()
        
        capture_window.bind('<Key>', on_key)
        capture_window.protocol("WM_DELETE_WINDOW", lambda: (cap.release(), capture_window.destroy()))
        
        update_frame()
    
    def delete_student(self):
        selection = self.tree.selection()
        
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one student!")
            return
        
        count = len(selection)
        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Delete {count} student(s) permanently?\nThis cannot be undone."
        )
        
        if not confirm:
            return
        
        deleted = 0
        failed = 0
        
        for student_id in selection:
            student_id = int(student_id)
            try:
                self.db.delete_student(student_id)
                
                if student_id in self.recognizer.embeddings_db:
                    del self.recognizer.embeddings_db[student_id]
                
                deleted += 1
            except Exception as e:
                failed += 1
        
        if deleted > 0:
            self.recognizer.save_embeddings()
        
        messagebox.showinfo("Done", f"Deleted: {deleted} | Failed: {failed}")
        self.load_students()