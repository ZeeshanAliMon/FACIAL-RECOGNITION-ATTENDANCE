import cv2
import numpy as np
import pickle
import os
from openvino.runtime import Core

class FaceRecognizer:
    def __init__(self,
                 face_model="models/face-recognition-resnet100-arcface-onnx.xml",
                 landmark_model="models/landmarks-regression-retail-0009.xml",
                 db_path="embeddings/face_embeddings.pkl",
                 max_embeddings_per_student=5):

        core = Core()

        face_model_obj = core.read_model(face_model)
        self.face_compiled = core.compile_model(face_model_obj, "CPU")
        self.face_input = self.face_compiled.input(0)
        self.face_output = self.face_compiled.output(0)
        face_shape = self.face_input.shape
        self.face_h, self.face_w = int(face_shape[2]), int(face_shape[3])

        landmark_model_obj = core.read_model(landmark_model)
        self.landmark_compiled = core.compile_model(landmark_model_obj, "CPU")
        self.landmark_input = self.landmark_compiled.input(0)
        self.landmark_output = self.landmark_compiled.output(0)
        landmark_shape = self.landmark_input.shape
        self.landmark_h, self.landmark_w = int(landmark_shape[2]), int(landmark_shape[3])

        self.db_path = db_path
        self.max_embeddings = max_embeddings_per_student
        # structure: {university_id: [emb1, emb2, ...]}
        self.embeddings_db = {}
        self.load_embeddings()

        print(f"[INFO] Face Recognition model loaded: {face_model}")
        print(f"[INFO] Landmarks model loaded: {landmark_model}")

    def load_embeddings(self):
       
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'rb') as f:
                    data = pickle.load(f)

                # normalize structure — ensure every value is a list of vectors
                cleaned = {}
                for uid, val in data.items():
                    uid = str(uid)  
                    if isinstance(val, np.ndarray) and val.ndim == 1:
                        
                        cleaned[uid] = [val]
                    elif isinstance(val, list):
                        # trim to max_embeddings keeping best ones
                        cleaned[uid] = self._select_best_embeddings(val, n=self.max_embeddings)
                    else:
                        continue

                self.embeddings_db = cleaned
                total = sum(len(v) for v in self.embeddings_db.values())
                print(f"[INFO] Loaded {len(self.embeddings_db)} students, {total} total embeddings")
            except Exception as e:
                print(f"[ERROR] Failed to load embeddings: {e}")
                self.embeddings_db = {}
        else:
            print(f"[WARNING] Embeddings file not found: {self.db_path}")
            self.embeddings_db = {}
    def save_embeddings(self):
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            with open(self.db_path, 'wb') as f:
                pickle.dump(self.embeddings_db, f)
            print(f"[INFO] Saved {len(self.embeddings_db)} students")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to save embeddings: {e}")
            return False

    def get_landmarks(self, face_crop):
        blob = cv2.resize(face_crop, (self.landmark_w, self.landmark_h))
        blob = blob.transpose((2, 0, 1))
        blob = blob[np.newaxis, :].astype(np.float32)
        output = self.landmark_compiled({self.landmark_input: blob})[self.landmark_output]
        return output.flatten()

    def align_face(self, face_crop, landmarks, output_size=128):
        h, w = face_crop.shape[:2]
        lm = landmarks.reshape(5, 2).copy()
        lm[:, 0] *= w
        lm[:, 1] *= h

        ref = np.array([
            [38.29, 51.70], [73.53, 51.50], [56.02, 71.73],
            [41.55, 92.37], [70.73, 92.20],
        ], dtype=np.float32)
        ref[:, 0] *= output_size / 112.0
        ref[:, 1] *= output_size / 112.0

        M, _ = cv2.estimateAffinePartial2D(lm, ref, method=cv2.LMEDS)
        if M is None:
            return cv2.resize(face_crop, (output_size, output_size))
        return cv2.warpAffine(face_crop, M, (output_size, output_size), flags=cv2.INTER_LINEAR)

    def get_embedding(self, face_crop):
        if face_crop is None or face_crop.size == 0:
            return None
        try:
            landmarks = self.get_landmarks(face_crop)
            aligned = self.align_face(face_crop, landmarks, output_size=self.face_h)
            blob = cv2.resize(aligned, (self.face_w, self.face_h))
            blob = blob.transpose((2, 0, 1))
            blob = blob[np.newaxis, :].astype(np.float32)
            output = self.face_compiled({self.face_input: blob})[self.face_output]
            emb = output.flatten().astype(np.float32)
            norm = np.linalg.norm(emb)
            if norm > 0:
                emb = emb / norm
            return emb
        except Exception as e:
            print(f"[ERROR] Embedding extraction failed: {e}")
            return None

    def _select_best_embeddings(self, embeddings, n=5):
        if len(embeddings) <= n:
            return embeddings
        # score each embedding by avg similarity to all others
        # higher avg similarity = more consistent/representative
        scores = []
        for i, emb in enumerate(embeddings):
            others = [embeddings[j] for j in range(len(embeddings)) if j != i]
            avg_sim = np.mean([np.dot(emb, o) for o in others])
            scores.append((avg_sim, i))
        scores.sort(reverse=True)
        best_indices = [idx for _, idx in scores[:n]]
        return [embeddings[i] for i in best_indices]

    def compare_embeddings(self, emb1, emb2):
        return 1.0 - np.dot(emb1, emb2)

    def recognize(self, face_crop, threshold=0.70):
        if face_crop is None or face_crop.size == 0:
            return None, 1.0, []
        if len(self.embeddings_db) == 0:
            return None, 1.0, []

        try:
            query_emb = self.get_embedding(face_crop)
            if query_emb is None:
                return None, 1.0, []

            best_id = None
            best_distance = float('inf')
            scores = []

            for university_id, stored_embs in self.embeddings_db.items():
                # find best matching embedding for this student
                min_dist = min(self.compare_embeddings(query_emb, emb) for emb in stored_embs)
                scores.append([university_id, min_dist])
                if min_dist < best_distance:
                    best_distance = min_dist
                    best_id = university_id

            if best_distance > threshold:
                return None, best_distance, scores

            return best_id, best_distance, scores

        except Exception as e:
            print(f"[ERROR] Recognition failed: {e}")
            return None, 1.0, []

    def add_person(self, university_id, face_crops):
        """Add or replace a student's embeddings. Accepts list of face crops."""
        if isinstance(face_crops, np.ndarray) and len(face_crops.shape) == 3:
            face_crops = [face_crops]

        embeddings = []
        for crop in face_crops:
            emb = self.get_embedding(crop)
            if emb is not None:
                embeddings.append(emb)

        if not embeddings:
            return False

        best = self._select_best_embeddings(embeddings, n=self.max_embeddings)
        self.embeddings_db[university_id] = best
        print(f"[INFO] Enrolled {university_id} with {len(best)} embeddings from {len(face_crops)} images")
        return True

    def remove_person(self, university_id):
        if university_id in self.embeddings_db:
            del self.embeddings_db[university_id]
            return True
        return False

    def get_all_ids(self):
        return list(self.embeddings_db.keys())

    def has_person(self, university_id):
        return university_id in self.embeddings_db