"""API tests for the Script endpoints (no live AI calls).

The script service dependency is overridden with a stub that uses a fake
provider, so these tests exercise routing, serialization, and persistence only.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.repository import Repository
from app.main import create_app
from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.providers.script_provider import ScriptProvider
from app.repositories.script_repository import ScriptRepository
from app.schemas import ContentPlan, VideoType
from app.services.script_service import ScriptService


class StubScriptProvider(ScriptProvider):
    name = "stub"

    def complete(self, prompt: str) -> str:
        if "hook" in prompt.lower():
            return "Stub hook line"
        if "cta" in prompt.lower():
            return "Stub CTA"
        if "scenes" in prompt.lower():
            return '{"scenes": []}'
        return "stub"


def _plan() -> ContentPlan:
    return ContentPlan(
        topic="AI automation for YouTube creators",
        priority=88,
        reason="Strong trend.",
        video_type=VideoType.SHORT,
        estimated_duration=60,
        audience="Tech creators",
        recommended_upload_time="18:00",
        source="google_trends",
        url="https://example.com/1",
    )


def _make_client(repository: Repository) -> TestClient:
    app: FastAPI = create_app()

    from app.dependencies import get_repository, get_script_repository, get_script_service

    # Share the same session factory so all repositories use one in-memory DB.
    shared_repo = ScriptRepository(repository._session_factory)

    def _svc() -> ScriptService:
        return ScriptService(repository=shared_repo, provider=StubScriptProvider(), config={})

    app.dependency_overrides[get_repository] = lambda: shared_repo
    app.dependency_overrides[get_script_repository] = lambda: shared_repo
    app.dependency_overrides[get_script_service] = _svc
    return TestClient(app)


def _seed_plan(repository: Repository) -> None:
    plan = _plan()
    repository.save_content_plan(plan, "exec-seed")


def test_script_run_and_latest_and_get(repository: Repository) -> None:
    _seed_plan(repository)
    client = _make_client(repository)

    run = client.post("/script/run")
    assert run.status_code == 200
    body = run.json()
    assert body["status"] == "completed"
    assert body["provider"] == "stub"
    script_id = body["script_id"]
    assert body["document"]["title"] == "AI automation for YouTube creators"
    assert body["document"]["hook"] == "Stub hook line"
    assert "scenes" in body["document"]

    latest = client.get("/script/latest")
    assert latest.status_code == 200
    assert latest.json()["id"] == script_id

    by_id = client.get(f"/script/{script_id}")
    assert by_id.status_code == 200
    assert by_id.json()["id"] == script_id


def test_script_run_without_plan_returns_404(repository: Repository) -> None:
    client = _make_client(repository)
    run = client.post("/script/run")
    assert run.status_code == 404


def test_script_get_missing_returns_404(repository: Repository) -> None:
    client = _make_client(repository)
    resp = client.get("/script/nope")
    assert resp.status_code == 404
