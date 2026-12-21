import os
import time

import numpy as np
import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "86400"))   # 24 hours
PREFIX = "fincache:entry:"

# Connects lazily: nothing happens until the first command is sent.
_client = redis.Redis.from_url(
    REDIS_URL, socket_connect_timeout=2, socket_timeout=2
)


def save(query: str, vector: np.ndarray, answer: str) -> None:
    entry_id = _client.incr("fincache:next_id")          # unique id, shared by all servers
    key = f"{PREFIX}{entry_id}"
    _client.hset(key, mapping={
        "query": query,
        "answer": answer,
        "vector": vector.astype(np.float32).tobytes(),   # 384 numbers -> raw bytes
        "created_at": int(time.time()),
    })
    _client.expire(key, TTL_SECONDS)                     # Redis deletes it after the TTL


def load_all() -> list[tuple[str, np.ndarray, str]]:
    entries = []
    for key in _client.scan_iter(match=f"{PREFIX}*"):
        data = _client.hgetall(key)
        if not data:                                     # expired between scan and read
            continue
        entries.append((
            data[b"query"].decode(),
            np.frombuffer(data[b"vector"], dtype=np.float32),
            data[b"answer"].decode(),
        ))
    return entries
        

def count() -> int:
    return sum(1 for _ in _client.scan_iter(match=f"{PREFIX}*"))


def clear() -> None:
    for key in _client.scan_iter(match=f"{PREFIX}*"):
        _client.delete(key)


def incr_stat(name: str) -> None:
    _client.incr(f"fincache:stats:{name}")          # atomic: safe for two servers at once


def get_stats() -> tuple[int, int]:
    hits = int(_client.get("fincache:stats:hits") or 0)
    misses = int(_client.get("fincache:stats:misses") or 0)
    return hits, misses


def reset_stats() -> None:
    _client.delete("fincache:stats:hits", "fincache:stats:misses")
 