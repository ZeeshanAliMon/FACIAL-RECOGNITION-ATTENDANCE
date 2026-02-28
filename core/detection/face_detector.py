import cv2
import numpy as np
from openvino.runtime import Core

class FaceDetector:
    def __init__(self, conf=0.4, model_path="models/face-detection-adas-0001.xml"):
        self.conf = conf
        core = Core()
        model = core.read_model(model_path)
        self.compiled = core.compile_model(model, "CPU")
        self.input_layer = self.compiled.input(0)
        self.output_layer = self.compiled.output(0)

    def detect(self, frame):
        h, w = frame.shape[:2]

        blob = cv2.resize(frame, (672, 384))
        blob = blob.transpose(2, 0, 1)   # HWC → CHW
        blob = blob[np.newaxis, :]

        detections = self.compiled([blob])[self.output_layer]

        faces = []
        for det in detections[0][0]:
            confidence = det[2]
            if confidence > self.conf:
                x1 = int(det[3] * w)
                y1 = int(det[4] * h)
                x2 = int(det[5] * w)
                y2 = int(det[6] * h)

                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)

                faces.append((x1, y1, x2, y2))

        return faces
