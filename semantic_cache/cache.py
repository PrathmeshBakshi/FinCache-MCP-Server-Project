import sys

import numpy as np
import redis

from semantic_cache import store
from semantic_cache.embedder import embed
from semantic_cache.guard import conflicts
from semantic_cache.llm import llm

_memory = []                              # fallback if Redis is down
_local_stats = {"hits": 0, "misses": 0}   # fallback counters


def _entries():
    try:
        return store.load_all()
    except redis.RedisError as e:
        print("REDIS ERROR (load):", repr(e), file=sys.stderr)
        return _memory


def _save(query, vector, answer):
    try:
        store.save(query, vector, answer)
    except redis.RedisError as e:
        print("REDIS ERROR (save):", repr(e), file=sys.stderr)
        _memory.append((query, vector, answer))


def cache_size() -> int:
    try:
        return store.count()
    except redis.RedisError as e:
        print("REDIS ERROR (count):", repr(e), file=sys.stderr)
        return len(_memory)


def _record(name: str) -> None:
    try:
        store.incr_stat(name)
    except redis.RedisError as e:
        print("REDIS ERROR (stats):", repr(e), file=sys.stderr)
        _local_stats[name] += 1


def get_stats() -> tuple[int, int]:
    try:
        return store.get_stats()
    except redis.RedisError:
        return _local_stats["hits"], _local_stats["misses"]


def ask(query: str, threshold: float = 0.78):
    q = embed(query)
    entries = _entries()
    best_score, best_idx = 0.0, None

    if entries:
        scores = [0.0 if conflicts(query, orig) else float(q @ vec)
                  for orig, vec, _ in entries]
        best_idx = int(np.argmax(scores))
        best_score = scores[best_idx]
        if best_score >= threshold:
            _record("hits")                       # <-- NEW: count a HIT
            return "HIT", entries[best_idx][2], best_score, entries[best_idx][0]

    answer = llm(query)
    _save(query, q, answer)
    _record("misses")                             # <-- NEW: count a MISS
    nearest = entries[best_idx][0] if best_idx is not None else None
    return "MISS", answer, best_score, nearest