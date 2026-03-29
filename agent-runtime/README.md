# Agent Runtime

Python FastAPI + LangGraph runtime for AI Money Mentor.

## Endpoints

- `POST /v1/portfolio/upload`
- `POST /v1/portfolio/analyze`
- `POST /v1/tax/upload`
- `POST /v1/tax/analyze`
- `POST /v1/fire/plan`
- `GET /healthz`

## Environment

- `DATABASE_URL`
- `REDIS_URL`
- `GEMINI_API_KEY`
- `GEMINI_MODEL` (default: `gemini-2.0-flash`)
- `PARSER_CACHE_TTL_SECONDS` (default: `3600`)
- `NODE_TIMEOUT_SECONDS` (default: `35`)

## Local Run

```bash
pip install -r agent-runtime/requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
