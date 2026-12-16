import numpy as np
from semantic_cache.embedder import embed
from semantic_cache.llm import llm
from semantic_cache.guard import conflicts

cache = []  # each item: (original_query, vector, answer)

def ask(query: str, threshold: float = 0.78):
    q = embed(query)
    best_score, best_idx = 0.0, None

    if cache:
        scores = [0.0 if conflicts(query, orig) else float(q @ vec) for orig, vec, _ in cache]
        best_idx = int(np.argmax(scores))
        best_score = scores[best_idx]
        if best_score >= threshold:
            return "HIT", cache[best_idx][2], best_score, cache[best_idx][0]

    answer = llm(query)
    cache.append((query, q, answer))
    nearest = cache[best_idx][0] if best_idx is not None else None
    return "MISS", answer, best_score, nearest