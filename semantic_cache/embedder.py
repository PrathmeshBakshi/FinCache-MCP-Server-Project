from sentence_transformers import SentenceTransformer
import numpy as np

_model = SentenceTransformer("all-MiniLM-L6-v2")

def embed(text: str) -> np.ndarray:
    v = _model.encode(text)
    return v / np.linalg.norm(v)   # normalized, so dot product = cosine similarity