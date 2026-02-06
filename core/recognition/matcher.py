from scipy.spatial.distance import cosine, euclidean
import numpy as np

class Matcher:
    def __init__(self, threshold=0.4, metric='cosine'):
        self.threshold = threshold
        self.metric = metric
    
    def match(self, query_embedding, database_embeddings):
        best_id = None
        best_distance = float('inf')
        
        for student_id, stored_embedding in database_embeddings.items():
            if self.metric == 'cosine':
                distance = cosine(query_embedding, stored_embedding)
            elif self.metric == 'euclidean':
                distance = euclidean(query_embedding, stored_embedding)
            else:
                distance = cosine(query_embedding, stored_embedding)
            
            if distance < best_distance:
                best_distance = distance
                best_id = student_id
        
        if best_distance > self.threshold:
            return None, best_distance
        
        return best_id, best_distance
    
    def verify(self, embedding1, embedding2, threshold=None):
        if threshold is None:
            threshold = self.threshold
        
        if self.metric == 'cosine':
            distance = cosine(embedding1, embedding2)
        else:
            distance = euclidean(embedding1, embedding2)
        
        return distance < threshold, distance