# API Reference

All endpoints are served under the FastAPI app (default `http://localhost:8000`).

## Health

`GET /health`
```json
{ "status": "ok", "service": "youtube-ai-agent", "version": "0.1.0" }
```

## Research

`GET /research`
Returns all stored `ResearchResult` records.

`POST /research/run`
Triggers the Research Agent across enabled providers, persists results, and
returns an orchestration summary:
```json
{
  "status": "completed",
  "research_count": 12,
  "topic": "...",
  "priority": 88,
  "reason": "...",
  "duration_ms": 123.4
}
```

## Planning

`GET /planning`
Returns all stored `ContentPlan` records.

`GET /planning/latest`
Returns the most recent `ContentPlan` (or 404 if none).

`POST /planning/run`
Runs the full research → planning pipeline and returns:
```json
{
  "status": "completed",
  "plan": { "topic": "...", "priority": 88, "video_type": "Short", ... }
}
```

## Data schemas

### ResearchResult
`title, source, category, trend_score (0-100), competition, published_at, url, summary`

### ContentPlan
`topic, priority (0-100), reason, video_type (Short|Long), estimated_duration, audience, recommended_upload_time, source, url`
