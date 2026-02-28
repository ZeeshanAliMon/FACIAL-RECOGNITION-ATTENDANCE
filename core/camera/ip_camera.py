import cv2
import numpy as np
import time
import threading


class IPCamera:
    def __init__(self, source, width=1920, height=1080, timeout=10):
        self.source = source
        self.width = width
        self.height = height
        self.timeout = timeout
        self.cap = None
        self._latest_frame = None
        self._lock = threading.Lock()
        self._running = False
        self._thread = None
        self.connect()

    def connect(self):
        if self.source == "0":
            self.source = 0
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.source)
            self.cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)
            self.cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot connect to camera: {self.source}")

        if isinstance(self.source, int):
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        self._running = True
        self._thread = threading.Thread(target=self._reader_loop, daemon=True)
        self._thread.start()

    def _reader_loop(self):
        """Continuously reads frames, always keeping only the latest one."""
        while self._running:
            if not self.cap or not self.cap.isOpened():
                time.sleep(0.1)
                continue
            ret, frame = self.cap.read()
            if ret:
                with self._lock:
                    self._latest_frame = frame
            else:
                time.sleep(0.01)

    def read(self):
        """Returns the latest frame captured by the background thread."""
        with self._lock:
            return self._latest_frame.copy() if self._latest_frame is not None else None

    def release(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        if self.cap:
            self.cap.release()
            self.cap = None
        self._latest_frame = None

    def is_opened(self):
        return self.cap is not None and self.cap.isOpened()

    def reconnect(self):
        self.release()
        time.sleep(1)
        self.connect()