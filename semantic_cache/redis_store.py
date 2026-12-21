import hashlib
import time

import numpy as np
import redis


class RedisStore:
    PREFIX = "fincache:entry:"

    def __init__(self, host="localhost", port=6379, ttl_seconds=3600):
        # decode_responses=False because the embedding is raw bytes
        self.r = redis.Redis(host=host, port=port, decode_responses=False)
        self.ttl = ttl_seconds

    def ping(self):
        return self.r.ping()

    def _key(self, question: str) -> str:
        # same question -> same key, so we never store duplicates
        digest = hashlib.sha256(question.strip().lower().encode()).hexdigest()[:16]
        return f"{self.PREFIX}{digest}"

    def save(self, question: str, embedding, answer: str) -> None:
        key = self._key(question)
        self.r.hset(key, mapping={
            "question": question,
            "answer": answer,
            "embedding": np.asarray(embedding, dtype=np.float32).tobytes(),
            "created_at": time.time(),
        })
        self.r.expire(key, self.ttl)

    def load_all(self) -> list[dict]:
        entries = []
        for key in self.r.scan_iter(match=f"{self.PREFIX}*"):
            d = self.r.hgetall(key)
            if not d:  # expired between scan and read
                continue
            entries.append({
                "question": d[b"question"].decode(),
                "answer": d[b"answer"].decode(),
                "embedding": np.frombuffer(d[b"embedding"], dtype=np.float32),
                "created_at": float(d[b"created_at"]),
            })
        return entries

    def count(self) -> int:
        return sum(1 for _ in self.r.scan_iter(match=f"{self.PREFIX}*"))

    def clear(self) -> None:
        for key in self.r.scan_iter(match=f"{self.PREFIX}*"):
            self.r.delete(key)