import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox
import yaml

class SettingsPage:
    def __init__(self, root):
        self.root = root
        self.root.title("System Settings")
        self.root.geometry("800x600")
        
        self.config_path = 'config/config.yaml'
        self.config = self.load_config()
        
        self.setup_ui()
    
    def load_config(self):
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except:
            return {}
    
    def save_config(self):
        try:
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False)
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save config: {e}")
            return False
    
    def setup_ui(self):
        title = Label(self.root, text="System Settings", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        system_frame = Frame(notebook)
        recognition_frame = Frame(notebook)
        email_frame = Frame(notebook)
        
        notebook.add(system_frame, text="System")
        notebook.add(recognition_frame, text="Recognition")
        notebook.add(email_frame, text="Email")
        
        self.setup_system_tab(system_frame)
        self.setup_recognition_tab(recognition_frame)
        self.setup_email_tab(email_frame)
        
        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=10)
        
        Button(button_frame, text="Save", command=self.save_settings, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Cancel", command=self.root.destroy, bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)
    
    def setup_system_tab(self, parent):
        frame = Frame(parent, padx=20, pady=20)
        frame.pack(fill=BOTH, expand=True)
        
        Label(frame, text="Detection Interval (seconds):").grid(row=0, column=0, sticky=W, pady=10)
        self.detection_interval = Entry(frame, width=30)
        self.detection_interval.insert(0, str(self.config.get('system', {}).get('detection_interval', 600)))
        self.detection_interval.grid(row=0, column=1, pady=10)
        
        Label(frame, text="Presence Threshold (0.0-1.0):").grid(row=1, column=0, sticky=W, pady=10)
        self.presence_threshold = Entry(frame, width=30)
        self.presence_threshold.insert(0, str(self.config.get('system', {}).get('presence_threshold', 0.75)))
        self.presence_threshold.grid(row=1, column=1, pady=10)
        
        Label(frame, text="Grace Period (seconds):").grid(row=2, column=0, sticky=W, pady=10)
        self.grace_period = Entry(frame, width=30)
        self.grace_period.insert(0, str(self.config.get('system', {}).get('grace_period', 1200)))
        self.grace_period.grid(row=2, column=1, pady=10)
        
        Label(frame, text="Target FPS:").grid(row=3, column=0, sticky=W, pady=10)
        self.fps = Entry(frame, width=30)
        self.fps.insert(0, str(self.config.get('system', {}).get('fps', 10)))
        self.fps.grid(row=3, column=1, pady=10)
    
    def setup_recognition_tab(self, parent):
        frame = Frame(parent, padx=20, pady=20)
        frame.pack(fill=BOTH, expand=True)
        
        Label(frame, text="Confidence Threshold (0.0-1.0):").grid(row=0, column=0, sticky=W, pady=10)
        self.confidence_threshold = Entry(frame, width=30)
        self.confidence_threshold.insert(0, str(self.config.get('recognition', {}).get('confidence_threshold', 0.4)))
        self.confidence_threshold.grid(row=0, column=1, pady=10)
        
        Label(frame, text="Min Face Size (pixels):").grid(row=1, column=0, sticky=W, pady=10)
        self.min_face_size = Entry(frame, width=30)
        self.min_face_size.insert(0, str(self.config.get('recognition', {}).get('min_face_size', 80)))
        self.min_face_size.grid(row=1, column=1, pady=10)
    
    def setup_email_tab(self, parent):
        frame = Frame(parent, padx=20, pady=20)
        frame.pack(fill=BOTH, expand=True)
        
        self.email_enabled = BooleanVar(value=self.config.get('email', {}).get('enabled', False))
        Checkbutton(frame, text="Enable Email Notifications", variable=self.email_enabled).grid(row=0, column=0, columnspan=2, sticky=W, pady=10)
        
        Label(frame, text="SMTP Server:").grid(row=1, column=0, sticky=W, pady=10)
        self.smtp_server = Entry(frame, width=30)
        self.smtp_server.insert(0, self.config.get('email', {}).get('smtp_server', 'smtp.gmail.com'))
        self.smtp_server.grid(row=1, column=1, pady=10)
        
        Label(frame, text="SMTP Port:").grid(row=2, column=0, sticky=W, pady=10)
        self.smtp_port = Entry(frame, width=30)
        self.smtp_port.insert(0, str(self.config.get('email', {}).get('smtp_port', 587)))
        self.smtp_port.grid(row=2, column=1, pady=10)
        
        Label(frame, text="Sender Email:").grid(row=3, column=0, sticky=W, pady=10)
        self.sender_email = Entry(frame, width=30)
        self.sender_email.insert(0, self.config.get('email', {}).get('sender_email', ''))
        self.sender_email.grid(row=3, column=1, pady=10)
        
        Label(frame, text="Sender Password:").grid(row=4, column=0, sticky=W, pady=10)
        self.sender_password = Entry(frame, width=30, show="*")
        self.sender_password.insert(0, self.config.get('email', {}).get('sender_password', ''))
        self.sender_password.grid(row=4, column=1, pady=10)
        
        Label(frame, text="Instructor Email:").grid(row=5, column=0, sticky=W, pady=10)
        self.instructor_email = Entry(frame, width=30)
        self.instructor_email.insert(0, self.config.get('email', {}).get('instructor_email', ''))
        self.instructor_email.grid(row=5, column=1, pady=10)
    
    def save_settings(self):
        try:
            self.config['system']['detection_interval'] = int(self.detection_interval.get())
            self.config['system']['presence_threshold'] = float(self.presence_threshold.get())
            self.config['system']['grace_period'] = int(self.grace_period.get())
            self.config['system']['fps'] = int(self.fps.get())
            
            self.config['recognition']['confidence_threshold'] = float(self.confidence_threshold.get())
            self.config['recognition']['min_face_size'] = int(self.min_face_size.get())
            
            self.config['email']['enabled'] = self.email_enabled.get()
            self.config['email']['smtp_server'] = self.smtp_server.get()
            self.config['email']['smtp_port'] = int(self.smtp_port.get())
            self.config['email']['sender_email'] = self.sender_email.get()
            self.config['email']['sender_password'] = self.sender_password.get()
            self.config['email']['instructor_email'] = self.instructor_email.get()
            
            if self.save_config():
                messagebox.showinfo("Success", "Settings saved successfully!\n\nRestart daemon for changes to take effect.")
                self.root.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Invalid input: {e}")