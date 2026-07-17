"""API tests for the REST endpoints (no live external calls).

The orchestrator dependency is overridden with in-memory stubs so the tests
exercise routing, serialization, and repository persistence only.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.repository import Repository
from app.main import create_app
from app.orchestrator import OrchestrationStatus
from app.schemas import CompetitionLevel, ContentPlan, ResearchResult, VideoType


def _result(title: str, trend: int) -> ResearchResult:
    return ResearchResult(
        title=title,
        source="google_trends",
        category="tech",
        trend_score=trend,
        competition=CompetitionLevel.LOW,
        url="https://example.com",
        summary="summary",
    )


def _plan() -> ContentPlan:
    return ContentPlan(
        topic="AI automation for YouTube creators",
        priority=88,
        reason="strong trend",
        video_type=VideoType.SHORT,
        estimated_duration=60,
        audience="tech",
        recommended_upload_time="18:00",
        source="google_trends",
        url="https://example.com",
    )


class StubOrchestrator:
    """Returns a fixed successful status with persisted side effects."""

    def __init__(self, repository: Repository) -> None:
        self._repository = repository

    async def run(self) -> OrchestrationStatus:
        results = [_result("AI automation for YouTube creators", 92)]
        self._repository.save_research_results("exec-1", results)
        plan = self._repository.save_content_plan(_plan(), "exec-1")
        return OrchestrationStatus(
            execution_id="exec-1",
            research_count=1,
            content_plan=plan,
            status="completed",
            duration_ms=12.5,
            warnings=[],
        )


def _make_client(repository: Repository) -> TestClient:
    app: FastAPI = create_app()
    from app.dependencies import get_orchestrator, get_repository

    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_orchestrator] = lambda: StubOrchestrator(repository)
    return TestClient(app)


def test_health(repository) -> None:
    client = _make_client(repository)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_get_research_empty_then_after_run(repository) -> None:
    client = _make_client(repository)
    assert client.get("/research").json() == []
    run = client.post("/research/run")
    assert run.status_code == 200
    body = run.json()
    assert body["status"] == "completed"
    assert body["research_count"] == 1
    assert body["topic"] == "AI automation for YouTube creators"

    listed = client.get("/research").json()
    assert len(listed) == 1
    assert listed[0]["title"] == "AI automation for YouTube creators"
    assert listed[0]["trend_score"] == 92
    assert listed[0]["source"] == "google_trends"


def test_planning_latest_and_list(repository) -> None:
    client = _make_client(repository)
    client.post("/planning/run")
    latest = client.get("/planning/latest")
    assert latest.status_code == 200
    plan = latest.json()
    assert plan["topic"] == "AI automation for YouTube creators"
    assert plan["priority"] == 88
    assert plan["video_type"] == "Short"
    assert plan["recommended_upload_time"] == "18:00"

    plans = client.get("/planning").json()
    assert len(plans) == 1
    assert plans[0]["audience"] == "tech"


def test_planning_run_returns_plan(repository) -> None:
    client = _make_client(repository)
    resp = client.post("/planning/run")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"
    assert body["plan"]["topic"] == "AI automation for YouTube creators"
