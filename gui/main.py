import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from PIL import Image, ImageTk

from gui.camera_page import CameraPage
from gui.students_page import StudentsPage
from gui.attendance_page import AttendancePage
from gui.sessions_page import SessionsPage
from gui.courses_page import CoursesPage
from gui.settings_page import SettingsPage

WINDOW_SIZE = "1320x840+20+20"
WIDTH = 1320
HEIGHT = 840

class AttendanceSystemGUI:
    def __init__(self, root):
        self.root = root
        self.root.geometry(WINDOW_SIZE)
        self.root.title("Face Recognition System")
        self.root.resizable(False, False)

        bg = Image.open("gui/images/bg.jpg").resize((WIDTH, HEIGHT))
        self.bg_img = ImageTk.PhotoImage(bg)

        bg_label = Label(self.root, image=self.bg_img)
        bg_label.place(x=0, y=0, width=WIDTH, height=HEIGHT)

        title = Label(
            bg_label,
            text="FACE RECOGNITION SYSTEM",
            font=("Arial", 20, "bold"),
            bg="yellow",
            fg="blue"
        )
        title.place(x=0, y=0, width=WIDTH, height=60)

        self.create_button(
            bg_label, "gui/images/camera.jpg",
            "Camera", self.open_camera,
            100, 120
        )

        self.create_button(
            bg_label, "gui/images/students.png",
            "Students", self.open_students,
            100, 360
        )

        self.create_button(
            bg_label, "gui/images/add.jpg",
            "Courses", self.open_courses,
            560, 120
        )

        self.create_button(
            bg_label, "gui/images/recognize.jpg",
            "Attendance", self.open_attendance,
            560, 360
        )
        
        self.create_button(
            bg_label, "gui/images/sessions.png",
            "Sessions", self.open_sessions,
            1020, 120
        )

        self.create_button(
            bg_label, "gui/images/settings.png",
            "Settings", self.settings,
            1020, 360
        )

    def create_button(self, parent, img_path, text, cmd, x, y):
        img = Image.open(img_path).resize((200, 160))
        photo = ImageTk.PhotoImage(img)

        btn_img = Button(parent, image=photo, command=cmd, cursor="hand2")
        btn_img.image = photo
        btn_img.place(x=x, y=y, width=200, height=160)

        btn_txt = Button(
            parent,
            text=text,
            command=cmd,
            bg="purple",
            fg="white",
            font=("Arial", 10, "bold"),
            cursor="hand2"
        )
        btn_txt.place(x=x, y=y + 160, width=200, height=40)

    def open_camera(self):
        win = Toplevel(self.root)
        CameraPage(win)

    def open_students(self):
        win = Toplevel(self.root)
        StudentsPage(win)
    
    def open_courses(self):
        win = Toplevel(self.root)
        CoursesPage(win)
    
    def open_attendance(self):
        win = Toplevel(self.root)
        AttendancePage(win)
    
    def open_sessions(self):
        win = Toplevel(self.root)
        SessionsPage(win)
    def settings(self):
        win = Toplevel(self.root)
        SettingsPage(win)

    def exit_app(self):
        self.root.destroy()

if __name__ == "__main__":
    root = Tk()
    AttendanceSystemGUI(root)
    root.mainloop()