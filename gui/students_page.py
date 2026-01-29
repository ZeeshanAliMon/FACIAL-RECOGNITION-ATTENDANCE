
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import *
from tkinter import ttk, messagebox
from database.manager import DatabaseManager

class StudentsPage:
    def __init__(self, root):
        self.root = root
        self.root.title("Students Management")
        self.root.geometry("1000x700")
        
        self.db = DatabaseManager()
        
        self.setup_ui()
        self.load_students()
    
    def setup_ui(self):
        title = Label(self.root, text="Students Management", font=("Arial", 18, "bold"), bg="#3498db", fg="white")
        title.pack(fill=X, pady=10)
        
        button_frame = Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=5)
        
        Button(button_frame, text="Add Student", command=self.add_student, bg="#27ae60", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Refresh", command=self.load_students, bg="#3498db", fg="white", width=15).pack(side=LEFT, padx=5)
        Button(button_frame, text="Back", command=self.root.destroy, bg="gray", fg="white", width=15).pack(side=LEFT, padx=5)
        
        tree_frame = Frame(self.root)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree = ttk.Treeview(tree_frame, yscrollcommand=scrollbar.set, columns=("ID", "Name", "Email"), show="headings")
        self.tree.pack(fill=BOTH, expand=True)
        
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading("ID", text="University ID")
        self.tree.heading("Name", text="Name")
        self.tree.heading("Email", text="Email")
        
        self.tree.column("ID", width=150)
        self.tree.column("Name", width=250)
        self.tree.column("Email", width=300)
    
    def load_students(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        students = self.db.get_all_students()
        
        for student in students:
            self.tree.insert("", END, values=(student.university_id, student.student_name, student.email or "N/A"))
    
    def add_student(self):
        add_window = Toplevel(self.root)
        add_window.title("Add New Student")
        add_window.geometry("400x300")
        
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
            uni_id = uni_id_entry.get()
            name = name_entry.get()
            email = email_entry.get()
            
            if not uni_id or not name:
                messagebox.showerror("Error", "University ID and Name are required!")
                return
            
            try:
                self.db.add_student(uni_id, name, email if email else None)
                messagebox.showinfo("Success", "Student added successfully!\n\nNote: To add face embeddings, run:\npython scripts/add_student.py")
                add_window.destroy()
                self.load_students()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add student: {e}")
        
        Button(add_window, text="Save", command=save, bg="#27ae60", fg="white", width=15).pack(pady=10)
        Button(add_window, text="Cancel", command=add_window.destroy, bg="gray", fg="white", width=15).pack()