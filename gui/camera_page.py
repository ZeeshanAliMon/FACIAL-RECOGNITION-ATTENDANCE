import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk
import cv2
from PIL import Image, ImageTk
import threading
import queue

from core.camera.camera_manager import CameraManager
from core.detection.person_tracker import PersonTracker
from core.detection.face_detector import FaceDetector
from core.recognition.face_recognizer_openvino import FaceRecognizer
from database.manager import DatabaseManager

class CameraPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Camera Monitor")
        self.root.geometry("1280x800")
        
        self.camera_manager = CameraManager()
        self.person_tracker = PersonTracker()
        self.face_detector = FaceDetector()
        self.recognizer = FaceRecognizer()
        self.db = DatabaseManager()
        
        self.running = False
        self.current_classroom_id = None
        self.frame_queue = queue.Queue(maxsize=2)
        
        self.setup_ui()
    
    def setup_ui(self):
        title = Label(self.root, text="Camera Monitor", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        control_frame = Frame(self.root)
        control_frame.pack(fill=X, padx=10, pady=5)
        
        Label(control_frame, text="Select Classroom:", font=("Arial", 12)).pack(side=LEFT, padx=5)
        
        self.classroom_var = StringVar()
        classrooms = self.get_classrooms()
        classroom_combo = ttk.Combobox(control_frame, textvariable=self.classroom_var, values=classrooms, width=20)
        classroom_combo.pack(side=LEFT, padx=5)
        if classrooms:
            classroom_combo.current(0)
        
        Button(control_frame, text="Start", command=self.start_monitoring, bg="green", fg="white", width=10).pack(side=LEFT, padx=5)
        Button(control_frame, text="Stop", command=self.stop_monitoring, bg="red", fg="white", width=10).pack(side=LEFT, padx=5)
        Button(control_frame, text="Back", command=self.on_close, bg="gray", fg="white", width=10).pack(side=LEFT, padx=5)
        
        self.video_frame = Label(self.root, bg="black")
        self.video_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        info_frame = Frame(self.root, bg="#ecf0f1")
        info_frame.pack(fill=X, padx=10, pady=5)
        
        self.info_label = Label(info_frame, text="Status: Stopped", font=("Arial", 12), bg="#ecf0f1")
        self.info_label.pack(pady=5)
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def get_classrooms(self):
        session = self.db.get_session()
        try:
            from database.models import Classroom
            classrooms = session.query(Classroom).all()
            return [f"{c.classroom_number} (ID: {c.classroom_id})" for c in classrooms]
        finally:
            session.close()
    
    def start_monitoring(self):
        if self.running:
            return
        
        selected = self.classroom_var.get()
        if not selected:
            return
        
        self.current_classroom_id = int(selected.split("ID: ")[1].split(")")[0])
        self.running = True
        
        self.thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.thread.start()
        
        self.update_frame()
        self.info_label.config(text=f"Status: Monitoring Classroom {selected}")
    
    def stop_monitoring(self):
        self.running = False
        self.info_label.config(text="Status: Stopped")
    
    def on_close(self):
        self.running = False
        self.root.destroy()
    
    def monitor_loop(self):
        while self.running:
            frame = self.camera_manager.capture_frame(self.current_classroom_id)
            
            if frame is None:
                continue
            
            frame = cv2.resize(frame, (640, 480))
            persons = self.person_tracker.track(frame)
            
            for x1, y1, x2, y2, tid in persons:
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # person_crop = frame[y1:y2, x1:x2]
                # if person_crop.size == 0:
                #     continue
                
                # faces = self.face_detector.detect(person_crop)
                # if faces:
                #     fx1, fy1, fx2, fy2 = faces[0]
                #     face_crop = person_crop[fy1:fy2, fx1:fx2]
                #     if face_crop.size > 0:
                #         # student_id, conf = self.recognizer.recognize(face_crop)
                #         # label = f"ID:{student_id} ({conf:.2f})" if student_id else f"Unknown ({conf:.2f})"
                #         color = (0, 255, 0) if student_id else (0, 0, 255)
                #         cv2.putText(frame, label, (x1, y1 - 10),
                #                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            cv2.putText(frame, f"Students: {len(persons)}", (20, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
            # cv2.imshow(frame)
            
            if not self.frame_queue.full():
                self.frame_queue.put(frame)
    
    def update_frame(self):
        if not self.running:
            return
        
        try:
            frame = self.frame_queue.get_nowait()
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            img = img.resize((1260, 650))
            imgtk = ImageTk.PhotoImage(image=img)
            self.video_frame.imgtk = imgtk
            self.video_frame.configure(image=imgtk)
        except queue.Empty:
            pass
        
        self.root.after(30, self.update_frame)