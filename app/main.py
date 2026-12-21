from fastapi import FastAPI
from pydantic import BaseModel, Field

from semantic_cache.cache import ask, cache_size, get_stats

app = FastAPI(title="Fin Cache MCP")


class AskRequest(BaseModel):
    query: str = Field(min_length=1)


class AskResponse(BaseModel):
    status: str
    answer: str
    score: float
    matched_query: str | None = None


class StatsResponse(BaseModel):
    hits: int
    misses: int
    total: int
    hit_rate: float
    cached_items: int


@app.get("/")
def root():
    return {"message": "Fin Cache MCP is running. Go to /docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(req: AskRequest):
    status, answer, score, matched = ask(req.query)
    return AskResponse(
        status=status,
        answer=answer,
        score=round(score, 4),
        matched_query=matched,
    )


@app.get("/stats", response_model=StatsResponse)
def stats_endpoint():
    hits, misses = get_stats()
    total = hits + misses
    return StatsResponse(
        hits=hits,
        misses=misses,
        total=total,
        hit_rate=round(hits / total, 4) if total else 0.0,
        cached_items=cache_size(),
    )