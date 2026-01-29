@echo off
echo Creating Attendance System Project Structure...
echo.

REM Main directories
mkdir config
mkdir models
mkdir core\camera
mkdir core\detection
mkdir core\recognition
mkdir core\tracking
mkdir database
mkdir services
mkdir api\routes
mkdir gui
mkdir scripts
mkdir utils
mkdir Dataset
mkdir embeddings
mkdir docs
mkdir tests
mkdir logs

REM Create Python files
echo. > config\config.yaml
echo. > config\cameras.yaml
echo. > config\thresholds.yaml

echo. > core\__init__.py
echo. > core\camera\__init__.py
echo. > core\camera\ip_camera.py
echo. > core\camera\camera_manager.py
echo. > core\camera\zoom_controller.py

echo. > core\detection\__init__.py
echo. > core\detection\person_tracker.py
echo. > core\detection\face_detector.py

echo. > core\recognition\__init__.py
echo. > core\recognition\face_recognizer_openvino.py
echo. > core\recognition\embedding_manager.py
echo. > core\recognition\matcher.py

echo. > core\tracking\__init__.py
echo. > core\tracking\temporal_tracker.py
echo. > core\tracking\presence_calculator.py

echo. > database\__init__.py
echo. > database\models.py
echo. > database\manager.py
echo. > database\schema.sql

echo. > services\__init__.py
echo. > services\attendance_daemon.py
echo. > services\session_scheduler.py
echo. > services\attendance_service.py
echo. > services\enrollment_service.py
echo. > services\export_service.py
echo. > services\email_service.py

echo. > api\__init__.py
echo. > api\main.py
echo. > api\routes\__init__.py
echo. > api\routes\students.py
echo. > api\routes\attendance.py
echo. > api\routes\sessions.py
echo. > api\routes\cameras.py

echo. > gui\__init__.py
echo. > gui\main.py
echo. > gui\camera_page.py

echo. > scripts\add_student.py
echo. > scripts\init_db.py
echo. > scripts\test_camera.py
echo. > scripts\benchmark.py
echo. > scripts\build_embeddings.py

echo. > utils\__init__.py
echo. > utils\logger.py
echo. > utils\image_utils.py
echo. > utils\validators.py

echo. > tests\__init__.py
echo. > tests\test_detection.py
echo. > tests\test_recognition.py
echo. > tests\test_attendance.py

echo. > docs\architecture.md
echo. > docs\deployment.md
echo. > docs\api_reference.md

echo. > requirements.txt
echo. > README.md
echo. > .gitignore

echo.
echo Project structure created successfully!
echo.
echo Next steps:
echo 1. Copy your models to the models/ folder
echo 2. Run: pip install -r requirements.txt
echo 3. Initialize database: python scripts/init_db.py
echo.
pause