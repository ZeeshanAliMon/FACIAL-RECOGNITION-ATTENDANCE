import pickle
import numpy as np
import os

class EmbeddingManager:
    def __init__(self, db_path='embeddings/buffalo_embeddings.pkl'):
        self.db_path = db_path
        self.embeddings = {}
        self.load()
    
    def load(self):
        if os.path.exists(self.db_path):
            with open(self.db_path, 'rb') as f:
                self.embeddings = pickle.load(f)
    
    def save(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with open(self.db_path, 'wb') as f:
            pickle.dump(self.embeddings, f)
    
    def add(self, student_id, embedding):
        self.embeddings[student_id] = embedding
    
    def get(self, student_id):
        return self.embeddings.get(student_id)
    
    def remove(self, student_id):
        if student_id in self.embeddings:
            del self.embeddings[student_id]
    
    def get_all(self):
        return self.embeddings
    
    def average_embeddings(self, embedding_list):
        return np.mean(embedding_list, axis=0)