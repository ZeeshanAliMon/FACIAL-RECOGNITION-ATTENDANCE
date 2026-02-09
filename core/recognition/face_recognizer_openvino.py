import cv2
import numpy as np
import pickle
import os
from openvino.runtime import Core
from scipy.spatial.distance import cosine

class FaceRecognizer:
    def __init__(self, model_xml="models/w600k_r50.xml", db_path="embeddings/buffalo_embeddings.pkl"):
        core = Core()
        model = core.read_model(model_xml)
        self.compiled = core.compile_model(model, "CPU")
        self.input_layer = self.compiled.input(0)
        self.output_layer = self.compiled.output(0)
        
        self.db_path = db_path
        self.embeddings_db = {}
        self.load_embeddings()
        
        print(f"[INFO] Face Recognition model loaded: {model_xml}")
    
    def load_embeddings(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'rb') as f:
                    self.embeddings_db = pickle.load(f)
                print(f"[INFO] Loaded {len(self.embeddings_db)} student embeddings")
            except Exception as e:
                print(f"[ERROR] Failed to load embeddings: {e}")
                self.embeddings_db = {}
        else:
            print(f"[WARNING] Embeddings file not found: {self.db_path}")
            self.embeddings_db = {}
    
    def preprocess(self, face_crop):
        if face_crop.size == 0:
            return None
        
        try:
            face = cv2.resize(face_crop, (112, 112))
            face = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
            face = face.astype(np.float32) / 255.0
            
            mean = np.array([0.5, 0.5, 0.5])
            std = np.array([0.5, 0.5, 0.5])
            face = (face - mean) / std
            
            face = face.transpose(2, 0, 1)
            face = np.expand_dims(face, axis=0)
            
            return face
        except Exception as e:
            print(f"[ERROR] Preprocessing failed: {e}")
            return None
    
    def get_embedding(self, face_crop):
        face = self.preprocess(face_crop)
        if face is None:
            return None
        
        try:
            out = self.compiled([face])[self.output_layer]
            emb = out.flatten()
            
            norm = np.linalg.norm(emb)
            if norm > 0:
                emb = emb / norm
            
            return emb
        except Exception as e:
            print(f"[ERROR] Embedding extraction failed: {e}")
            return None
    
    def compare_embeddings(self, emb1, emb2):
        return cosine(emb1, emb2)
    
    def recognize(self, face_crop, threshold=0.35):
        if face_crop is None or face_crop.size == 0:
            return None, 1.0
        
        if len(self.embeddings_db) == 0:
            return None, 1.0
        
        try:
            query_emb = self.get_embedding(face_crop)
            if query_emb is None:
                return None, 1.0
            
            best_id = None
            best_distance = float('inf')
            
            for student_id, stored_emb in self.embeddings_db.items():
                distance = self.compare_embeddings(query_emb, stored_emb)
                
                if distance < best_distance:
                    best_distance = distance
                    best_id = student_id
            
            if best_distance > threshold:
                return None, best_distance
            
            return best_id, best_distance
        except Exception as e:
            print(f"[ERROR] Recognition failed: {e}")
            return None, 1.0
    
    def add_person(self, student_id, face_crop):
        embedding = self.get_embedding(face_crop)
        if embedding is not None:
            self.embeddings_db[student_id] = embedding
            return True
        return False
    
    def add_person_multiple(self, student_id, face_crops):
        embeddings = []
        for face_crop in face_crops:
            emb = self.get_embedding(face_crop)
            if emb is not None:
                embeddings.append(emb)
        
        if len(embeddings) == 0:
            return False
        
        avg_embedding = np.mean(embeddings, axis=0)
        self.embeddings_db[student_id] = avg_embedding
        return True
    
    def save_embeddings(self):
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            with open(self.db_path, 'wb') as f:
                pickle.dump(self.embeddings_db, f)
            print(f"[INFO] Saved {len(self.embeddings_db)} embeddings to {self.db_path}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to save embeddings: {e}")
            return False
    
    def remove_person(self, student_id):
        if student_id in self.embeddings_db:
            del self.embeddings_db[student_id]
            return True
        return False
    
    def get_all_ids(self):
        return list(self.embeddings_db.keys())