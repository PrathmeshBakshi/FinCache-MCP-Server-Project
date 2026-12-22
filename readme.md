# FinTech Cache MCP

A **semantic cache for fintech queries**, exposed both as a REST API (FastAPI) and as a tool for AI assistants (Model Context Protocol).

A normal cache only matches identical text. A semantic cache matches **meaning**: "Explain dividends in shares" can reuse the stored answer to "What is a stock dividend?", so the LLM is not called twice.

> **Status:** work in progress. Semantic cache, intent guard, Redis storage with expiry, real LLM calls (Groq), FastAPI, MCP server and Docker Compose are in place. Tools for live market data are not built yet. See the [roadmap](#roadmap).

---

## Why this project

Calling an LLM is slow and costs money, and many users ask the same question in different words. In finance there is an extra risk: look-alike questions can have **opposite** answers ("open" vs "close" an account, "buy" vs "sell" a stock). A cache that treats them as the same returns a wrong answer, which is worse than no cache at all.

This project explores that trade-off with measurements, not guesses.

---

## How it works

```
question
   │
   ▼
embed()            sentence → 384-number vector (all-MiniLM-L6-v2, runs locally)
   │
   ▼
compare            cosine similarity with every stored question
   │               (intent guard forces the score to 0 for opposite-meaning pairs)
   ▼
best score ≥ threshold (0.78)?
   │
   ├── yes → HIT : return the stored answer, no LLM call
   └── no  → MISS: call the LLM, store question + vector + answer in Redis
```

The same `ask()` function in `semantic_cache/cache.py` serves every caller:

```
Browser / app ──► FastAPI  (POST /ask) ──┐
                                          ├──► ask() ──► cache ──► HIT / MISS
AI assistant  ──► MCP server (tool)  ────┘
```

---

## Features

- **Semantic matching** with sentence-transformers (`all-MiniLM-L6-v2`) and cosine similarity
- **Tunable threshold** (currently `0.78`, chosen from measured data)
- **Intent guard** that blocks look-alike questions with opposite meaning (open/close, buy/sell, deposit/withdraw, credit/debit, fixed/recurring, simple/compound, dividend/split, inflation/deflation, apply/repay)
- **FastAPI service** with request validation (Pydantic), automatic docs and live hit/miss statistics
- **MCP server** exposing the cache as AI-callable tools
- **Evaluation script** that reports precision, recall and false hits for any threshold
- **Editable install** (`pyproject.toml`) so imports work from any folder

---

## Project structure

```
.
├── app/
│   ├── __init__.py
│   └── main.py              FastAPI app: /ask, /stats, /health
├── mcp_server/
│   ├── __init__.py
│   └── server.py            MCP server: semantic_cache_ask, cache_info
├── semantic_cache/
│   ├── __init__.py
│   ├── embedder.py          text -> normalized vector
│   ├── cache.py             ask() (HIT / MISS logic)
│   ├── store.py             Redis storage with expiry and hit/miss counters
│   ├── guard.py             intent guard (opposite-meaning detector)
│   ├── llm.py               Groq LLM call
│   └── check.py             one-off setup check for the embedding model
├── Tests/
│   ├── Day1_demo.py         runs sample queries through the cache
│   ├── evaluate.py          labeled pairs -> precision / recall per threshold
│   ├── mcp_client_test.py   starts the MCP server and calls its tools
│   ├── check_llm.py         checks the Groq key and model
│   └── benchmark.py         measures hit and miss response times
├── Dockerfile
├── docker-compose.yml       API + Redis
├── pyproject.toml           makes `semantic_cache` installable
├── requirements.txt
└── README.md
```

---

## Getting started

**Requirements:** Python 3.10+ (developed on 3.13), Git.

```powershell
# 1. Clone and enter the project
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

# 2. Create and activate a virtual environment (Windows PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install dependencies and the project itself
pip install -r requirements.txt
pip install -e .
```

On macOS or Linux, activate with `source venv/bin/activate`.

The first run downloads the embedding model (about 90 MB) once.

### Add your Groq key

Create a `.env` file in the project root. It is ignored by Git.

```
GROQ_API_KEY=your-key-here
```

### Run with Docker (API and Redis)

```powershell
docker compose up --build
```

Open <http://127.0.0.1:8000/docs>. To test the MCP server inside Docker:

```powershell
docker compose run --rm api python -m Tests.mcp_client_test
```

### Run the API without Docker

The cache uses Redis at `redis://localhost:6379/0` (set `REDIS_URL` to change it). If Redis is not reachable, it falls back to memory.


```powershell
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for the interactive documentation.

### Run the MCP server test

```powershell
python -m Tests.mcp_client_test
```

This starts the MCP server as a child process, lists its tools and calls them.

### Run the demo and the evaluation

```powershell
python -m Tests.Day1_demo
python -m Tests.evaluate
```

Run these from the project root, and write the module name without `.py`.

---

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Is the service alive? |
| `POST` | `/ask` | Ask a question; returns HIT or MISS |
| `GET` | `/stats` | Hits, misses, hit rate, cached items |

**Example**

```http
POST /ask
{"query": "Explain dividends in shares"}
```

```json
{
  "status": "HIT",
  "answer": "(LLM answer for: What is a stock dividend?)",
  "score": 0.8028,
  "matched_query": "What is a stock dividend?"
}
```

Invalid bodies (missing or empty `query`) are rejected automatically with `422`.

## MCP tools

| Tool | Purpose |
|---|---|
| `semantic_cache_ask(query)` | Answer a finance question through the cache (HIT or MISS) |
| `cache_info()` | Number of answers currently stored |

The server uses the **stdio** transport. It is started by the MCP client, so do not use `print()` inside it (stdout carries the protocol).

---

## Results

Evaluation on a hand-labeled set of **22 question pairs** (10 same meaning, 12 different meaning), threshold `0.78`:

| | Embeddings only | + intent guard |
|---|---|---|
| Precision | 0.90 | **1.00** |
| Recall | 0.90 | 0.90 |
| False hits | 1 | **0** |
| Pairs classified correctly | 20 / 22 | **21 / 22** |

**What the measurements showed**

- A threshold of `0.85` missed real paraphrases (for example "Steps to start a savings account" scored 0.85 against "How do I open a savings account?").
- "How do I close a savings account?" scored **0.76** against "How do I open a savings account?", a false hit at the earlier threshold of 0.75.
- "How do I buy a stock?" vs "How do I sell a stock?" scored **0.85**, higher than several true paraphrases, so no threshold alone could block it without destroying recall.
- Embedding similarity measures how alike two sentences look, not whether their intent matches. That is why the guard exists.

**Honest limits of these numbers**

- 22 pairs is a small sample, and the guard's word list was chosen after seeing the failures, so the set favours it.
- The guard only catches contrasts that are listed. It is a safety net, not understanding.
- A larger, independently written test set is planned.

---

## Benchmark

23 questions, `openai/gpt-oss-20b` on Groq, one PC, one run.

| Measure | Result |
|---|---|
| Median response, cache hit | 36 ms |
| Median response, LLM call | 1433 ms |
| Paraphrases served from cache | 10 / 10 |
| False hits on look-alike questions | 0 / 3 (all pairs covered by the intent guard) |

The paraphrases are mostly simple rewordings, so this is an easy test.

---

## Progress log

| Day | Date | What was built |
|---|---|---|
| 1 | 15-16 Dec | Embeddings + cosine-similarity cache, HIT/MISS logic, threshold tuning, intent guard, labeled evaluation script, first Git commit |
| 2 | 16 Dec | FastAPI service with `/ask`, `/stats`, `/health`, Pydantic validation, Swagger docs, hit-rate counters |
| 3 | 17 Dec | MCP server exposing the cache as tools, tested with a Python MCP client |
| 4 | 17-21 Dec | Moved the cache to Redis (shared, with expiry) |
| 5 | 22 Dec | Groq LLM call, benchmark, Docker Compose |

---

## Known limitations

- Similarity is computed by loading and scanning all cached entries, which is fine for small caches only.
- Cached answers expire after 24 hours (`CACHE_TTL_SECONDS`), which is still too long for time-sensitive data such as prices.
- LLM errors are not handled by the API or the MCP server.
- The API has no authentication.
- The intent guard is a hand-written rule list.
- There are no tools for stock prices, exchange rates, fundamentals or news yet.

---

## Roadmap

- [x] Semantic cache core with tunable threshold
- [x] Intent guard and labeled evaluation
- [x] FastAPI service with statistics
- [x] MCP server with tools
- [x] Redis storage shared by the API and the MCP server, with TTL
- [x] Docker and `docker-compose` (API + Redis; the MCP server runs on demand)
- [x] Real LLM call with latency benchmark
- [ ] Cost-saved metrics
- [ ] Market data tools (stock prices, exchange rates, fundamentals, news)
- [ ] Larger independent test set (50+ pairs) and a stronger guard
- [ ] Optional: Redis vector search instead of scanning in Python
- [ ] Automated tests (pytest) and CI
- [ ] Logging, API-key protection, optional deployment
- [ ] Demo with a real MCP host (for example Claude Desktop)

---

## Tech stack

Python, sentence-transformers, NumPy, FastAPI, Uvicorn, Pydantic, MCP Python SDK (`mcp[cli]<2`), Redis, Docker, Groq, Git.

## What I learned so far

- Why a tuned threshold needs measurement (precision vs recall), and why a wrong cache hit costs more than a miss in finance
- How an embedding turns meaning into numbers, and why normalized vectors make cosine similarity a dot product
- How an API request flows: routing, validation, handler, response
- How MCP hosts, clients, servers and tools fit together, and why stdio servers must never print to stdout
- Package structure, editable installs and why imports depend on where Python is started