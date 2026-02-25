import cv2
import numpy as np

class IPCamera:
    def __init__(self, source, width=1920, height=1080, timeout=10):
        self.source = source
        self.width = width
        self.height = height
        self.timeout = timeout
        self.cap = None
        self.connect()
    
    def connect(self):
        if self.source == "0":
            self.source = 0
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.source)
            self.cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)  # 5 second timeout
            self.cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)

        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot connect to camera: {self.source}")

        if isinstance(self.source, int):
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        
    def read(self):
        if not self.cap or not self.cap.isOpened():
            return None
        
        ret, frame = self.cap.read()
        return frame if ret else None
    
    def release(self):
        if self.cap:
            self.cap.release()
            self.cap = None
    
    def is_opened(self):
        return self.cap is not None and self.cap.isOpened()
    
    def reconnect(self):
        self.release()
        self.connect()