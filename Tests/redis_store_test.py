import numpy as np
from semantic_cache.redis_store import RedisStore

store = RedisStore(ttl_seconds=60)
print("ping:", store.ping())

store.clear()
store.save("What is a mutual fund?", np.random.rand(384), "A pooled investment vehicle...")
print("count:", store.count())

for e in store.load_all():
    print(e["question"], "|", e["embedding"].shape, "|", e["answer"][:30])