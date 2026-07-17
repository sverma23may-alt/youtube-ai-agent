# YouTube AI Agent — Sprint 2

A modular, production-ready research-and-planning agent for YouTube content
strategy. Sprint 2 delivers the **Research Agent**, **Planning Agent**, and an
**Orchestrator/Manager** exposed through a FastAPI REST API and a React+TS
dashboard. Video generation and uploads are explicitly out of scope for Sprint 2.

This project is independent of the existing `Iris` project and shares no code,
configuration, or runtime.

## Architecture

```
youtube-ai-agent/
├── backend/      FastAPI + SQLAlchemy (SQLite in dev, PostgreSQL-ready)
├── frontend/     React + TypeScript (Vite) dashboard
├── docs/         Project documentation
└── docker/       Container build & compose definitions
```

### Components

| Layer        | Responsibility                                              |
|--------------|-------------------------------------------------------------|
| Research     | Collect trend signals from Google Trends, YouTube Search, Google News (extensible). |
| Planning     | Score, rank, dedupe, and produce a structured `ContentPlan`. |
| Orchestrator | Coordinates research → planning, persists, and logs runs.   |
| API          | REST endpoints for research, planning, and orchestration.   |
| DB / Repo    | SQLAlchemy repository pattern; portable across SQLite/PG.   |

## Quick start

### Backend
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
pytest -q
uvicorn app.main:app --reload   # http://localhost:8000/docs
```

### Frontend
```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173 (proxies /api -> :8000)
```

### Docker
```bash
docker compose -f docker/docker-compose.yml up --build
```

## Configuration

Set via environment variables (see `backend/app/config.py`):

- `DATABASE_URL` — SQLite or PostgreSQL connection string.
- `YOUTUBE_API_KEY`, `GOOGLE_TRENDS_ENABLED`, `GOOGLE_NEWS_ENABLED`, etc.

Providers degrade gracefully (return empty results) when their API keys are
absent, so the pipeline runs without external credentials in development/tests.

## Testing

`pytest` with `asyncio_mode="auto"`. All tests use mocks / stub providers and
an in-memory SQLite database — **no live network calls**.
