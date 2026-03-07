 
# Facial Recognition Attendance System

An automated attendance tracking system using facial recognition via IP cameras.

---

## Requirements

- Windows 10/11 (64-bit)
- Python 3.9 or 3.10
- Webcam or IP Camera (Android app: **IP Webcam** recommended)
- Internet connection (for email notifications)

---

## Installation

**1. Install Python 3.10**
Download from https://www.python.org/downloads/
During install, check **"Add Python to PATH"**

**2. Install dependencies**
Open a terminal in the project folder and run:
```
pip install -r requirements.txt
```

**3. Initialize the database**
```
python scripts/init_db.py
```

---

## Configuration

All settings are in `config/config.yaml`.

### Email Setup
```yaml
email:
  enabled: True
  sender_email: your_gmail@gmail.com
  sender_password: your_app_password   # Google App Password, not your Gmail password
  instructor_email: instructor@university.edu
```

To generate a Gmail App Password:
1. Go to https://myaccount.google.com/security
2. Enable 2-Step Verification
3. Search "App Passwords" → Generate → Copy the 16-character password

### Camera Setup
Edit `config/cameras.yaml`:
```yaml
cameras:
  - classroom_id: 1
    classroom_number: "101"
    url: "0"           # 0 = built-in webcam
    active: true

  - classroom_id: 2
    classroom_number: "102"
    url: "http://192.168.1.5:8080/video"   # IP camera URL
    active: true
```

For Android IP camera, install **IP Webcam** app, start server, use the URL shown in the app.

### Attendance Thresholds
```yaml
system:
  detection_interval: 30      # seconds between each detection cycle
  presence_threshold: 0.75    # student must be detected in 75% of intervals to be marked Present
                               # below 50% = Absent, 50-75% = Late

recognition:
  confidence_threshold: 0.70  # face matching strictness (cosine distance)
                               # lower = more strict (fewer false matches)
                               # higher = more lenient (may match wrong person)
                               # recommended range: 0.55 - 0.75
```

---

## Running the System

### Start the GUI
```
python gui/main.py
```

### Start the Attendance Daemon (background recognition)
```
python services/attendance_daemon3.py
```

Run **both** at the same time — GUI for management, daemon for recognition.

---

## First Time Setup (Step by Step)

**Step 1 — Add Classrooms**
GUI → Camera/Classrooms → Add classroom with room number

**Step 2 — Add Courses and Sections**
GUI → Courses → Add Course → Add Section
- Set instructor email per section for automatic report delivery
- Import from Excel using `templates/courses_template.xlsx` and `templates/sections_template.xlsx`

**Step 3 — Add Students**
GUI → Students → Import from File
- Use `templates/students_template.xlsx`
- Required columns: `university_id`, `student_name`
- Optional: `email` (needed for absence notifications)

**Step 4 — Enroll Students**
GUI → Courses → select section → Enroll Students

**Step 5 — Register Face Images**
GUI → Students → select student → Add Face Images
- Use webcam capture (press SPACE to capture, ESC when done)
- Capture at least 5 photos from slightly different angles
- Good lighting is important

**Step 6 — Schedule Sessions**
GUI → Sessions → Import Sessions
- Use `templates/sessions_template.xlsx`
- Required columns: `course_code`, `section_number`, `session_date`, `start_time`, `duration_minutes`

**Step 7 — Run**
Start the daemon before the session start time. It automatically detects active sessions and begins recognition.

---

## Template Files

Located in `templates/` folder:

| File | Purpose | Required Columns |
|------|---------|-----------------|
| `students_template.xlsx` | Import students | university_id, student_name, email (optional) |
| `courses_template.xlsx` | Import courses | course_code, course_name |
| `sections_template.xlsx` | Import sections | course_code, section_number, classroom_number, schedule_type, start_time, duration_minutes, instructor_email (optional) |
| `sessions_template.xlsx` | Import sessions | course_code, section_number, session_date, start_time, duration_minutes |

**Important:** Do not change column names. Date format must be `YYYY-MM-DD`. Time format must be `HH:MM`.

---

## Reports

Attendance reports are automatically saved to the `reports/` folder as Excel files after each session ends. Reports are also emailed to the section instructor automatically.

Color coding in reports:
- 🟢 Green = Present
- 🟡 Yellow = Late
- 🔴 Red = Absent

---

## Troubleshooting

**Camera not connecting**
- Check the URL in `config/cameras.yaml`
- Make sure phone and PC are on the same WiFi network
- Try opening the camera URL in a browser first

**Face not recognized / wrong person recognized**
- Re-register face images in better lighting
- Lower `confidence_threshold` in config (e.g. 0.55) to be more strict
- Make sure student is enrolled in the section
- Ensure camera has clear view of faces

**Student marked absent when present**
- Lower `confidence_threshold` slightly (e.g. 0.72) to be more lenient
- Check camera angle and lighting
- Re-register face images

**Emails not sending**
- Check App Password is correct (not your Gmail password)
- Make sure `enabled: True` in config
- Check student email addresses are valid in the database

**Session not starting**
- Check session date and time are correct
- Make sure daemon is running before session start time
- Check classroom camera is active in `config/cameras.yaml`

---

## Support

For issues contact the development team.