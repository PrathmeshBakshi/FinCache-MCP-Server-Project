from mcp.server.fastmcp import FastMCP

from semantic_cache.cache import ask, cache_size

mcp = FastMCP("Fin Cache")


@mcp.tool()
def semantic_cache_ask(query: str) -> dict:
    """Answer a finance question using a semantic cache.

    If a question with the same meaning was answered before, the stored
    answer is returned (status HIT) without calling the LLM. Otherwise the
    LLM is called and the answer is stored (status MISS).
    """
    status, answer, score, matched = ask(query)
    return {
        "status": status,
        "answer": answer,
        "score": round(score, 4),
        "matched_query": matched,
    }


@mcp.tool()
def cache_info() -> dict:
    """Return how many answers are currently stored in the cache."""
    return {"cached_items": cache_size()}


if __name__ == "__main__":
    mcp.run()