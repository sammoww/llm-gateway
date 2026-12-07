# Resilient LLM Gateway

An OpenAI-compatible gateway that sits between your apps and LLM providers. It sends each request to **Google Gemini** first, **automatically fails over to Groq** when Gemini times out, is rate-limited or errors, and **caches** repeated prompts so they return in milliseconds at no API cost.

Any OpenAI client, LangChain app or agent framework can use it by changing only the base URL.

## Why

Apps that call one LLM provider directly break when that provider rate-limits (429) or goes down (5xx), and they pay again for identical prompts. Putting a gateway in front solves both problems in one place, without changing client code.

## Architecture

```mermaid
flowchart LR
    C[Client app<br/>OpenAI SDK / LangChain] -->|POST /v1/chat/completions| G
    subgraph G[LLM Gateway · FastAPI]
        CA{LRU + TTL cache}
        R[Failover router]
        CA -- miss --> R
    end
    CA -- hit · ~ms, $0 --> C
    R -->|primary| P1[Google Gemini]
    R -.->|on timeout / 429 / 5xx| P2[Groq · Llama 3.1]
```

## Features

- **OpenAI-compatible API:** `POST /v1/chat/completions` with the standard request and response schema (validated with Pydantic v2).
- **Automatic failover:** a primary/fallback router built on async `httpx`. If Gemini fails, the same request goes to Groq without the client noticing. Returns `502` only when both providers fail.
- **Response cache:** in-memory LRU cache with a TTL. Exact-match keys are built from the model, messages and parameters. Size and TTL are configurable.
- **Observability headers:** every response reports `X-Gateway-Cache` (HIT/MISS), `X-Gateway-Provider-Used`, `X-Gateway-Model-Used`, `X-Gateway-Fallback-Triggered` and `X-Gateway-Latency-Ms`, plus token usage in the body.
- **Ops endpoints:** `/health`, `/v1/models`, `/v1/cache/stats`, `/v1/cache/clear`.
- **Tested:** pytest suite covering cache behaviour and cached API responses.

## Tech stack

Python 3.12 · FastAPI · Uvicorn · HTTPX (async) · Pydantic v2 · pytest

## Project structure

```
app/
├── main.py            # FastAPI app factory, CORS, startup logging
├── config.py          # Settings from environment variables
├── api/routes.py      # /v1/chat/completions, /health, /v1/models, cache endpoints
├── api/schemas.py     # OpenAI-compatible request/response models
├── core/router.py     # Primary → fallback failover logic
├── core/cache.py      # LRU + TTL response cache
└── providers/         # Provider adapters (base, gemini, groq)
tests/                 # pytest suite
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full design notes.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your GOOGLE_API_KEY and GROQ_API_KEY
python -m app.main            # serves on http://localhost:8000
```

Call it like OpenAI:

```bash
curl -s localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Explain retries with exponential backoff in one line."}]}' -i
```

Or from the OpenAI Python SDK:

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="unused")
client.chat.completions.create(model="auto", messages=[{"role": "user", "content": "Hi"}])
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `GOOGLE_API_KEY` | none | Gemini (primary) |
| `GROQ_API_KEY` | none | Groq (fallback) |
| `GATEWAY_PORT` | `8000` | Port to serve on |
| `CACHE_ENABLED` | `true` | Turn the response cache on or off |
| `CACHE_TTL_SECONDS` | `3600` | Cache entry lifetime |
| `CACHE_MAX_ENTRIES` | `1000` | LRU capacity |

## Tests

```bash
pip install pytest pytest-asyncio
pytest -q
```

## Roadmap

- Streaming (SSE) passthrough
- Per-key rate limiting and stricter gateway auth
- Prometheus metrics endpoint
- Persistent cache (Redis or SQLite)
