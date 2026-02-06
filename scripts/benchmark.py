import re
from datetime import datetime

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_university_id(uni_id):
    return len(uni_id) > 0 and len(uni_id) <= 50

def validate_time_format(time_str):
    try:
        datetime.strptime(time_str, '%H:%M')
        return True
    except:
        return False

def validate_date_format(date_str):
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except:
        return False

def validate_camera_url(url):
    if isinstance(url, int):
        return True
    
    if url.startswith('rtsp://') or url.startswith('http://'):
        return True
    
    return False

def validate_presence_ratio(ratio):
    return 0.0 <= ratio <= 1.0

def validate_confidence(confidence):
    return 0.0 <= confidence <= 1.0