"""API tests for the Production endpoints (mock rendering; no live calls)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.repository import Repository
from app.main import create_app
from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.models.video_job import JobStatus, VideoJob
from app.queue.job_queue import JobQueue
from app.repositories.production_repository import JobRepository, VideoRepository
from app.repositories.script_repository import ScriptRepository
from app.services.production_service import ProductionService


def _make_client(repository: Repository) -> TestClient:
    app: FastAPI = create_app()
    from app.dependencies import get_repository, get_production_service

    # Share one session factory across all repositories for the in-memory DB.
    factory = repository._session_factory
    job_repo = JobRepository(factory)
    video_repo = VideoRepository(factory)
    script_repo = ScriptRepository(factory)
    queue = JobQueue(job_repo)
    service = ProductionService(queue, job_repo, video_repo, script_repo, config={})

    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_production_service] = lambda: service
    return TestClient(app)


def _seed_script(repository: Repository, script_id: str = "script-seed") -> None:
    script_repo = ScriptRepository(repository._session_factory)
    doc = ScriptDocument(
        id=script_id,
        title="Seeded script",
        hook="Hook",
        voice_style=VoiceStyle.ENERGETIC,
        estimated_duration=60,
        scenes=[ScriptScene(scene=1, duration=10, voiceover="v", visual_prompt="p", caption="c")],
        keywords=["ai"],
        hashtags=["#AI"],
        provider="stub",
        model="stub-1",
    )
    script_repo.save_script(doc)


def test_enqueue_and_run_and_package_flow(repository: Repository) -> None:
    _seed_script(repository)
    client = _make_client(repository)

    enq = client.post("/production/jobs", json={"script_id": "script-seed"})
    assert enq.status_code == 200
    job = enq.json()["job"]
    assert job["status"] == "queued"

    run = client.post(f"/production/jobs/{job['id']}/run")
    assert run.status_code == 200
    assert run.json()["status"] in ("done", "completed")

    jobs = client.get("/production/jobs").json()
    assert jobs[0]["status"] in ("done", "completed")

    pkgs = client.get("/production/packages").json()
    assert len(pkgs) == 1
    assert pkgs[0]["title"] == "Seeded script"
    assert any(a["kind"] == "video" for a in pkgs[0]["artifacts"])

    pkg_get = client.get(f"/production/packages/{pkgs[0]['id']}")
    assert pkg_get.status_code == 200


def test_enqueue_latest_requires_script(repository: Repository) -> None:
    client = _make_client(repository)
    resp = client.post("/production/jobs", json={})
    # No script seeded -> 404 from service.
    assert resp.status_code == 404


def test_get_missing_job_returns_404(repository: Repository) -> None:
    client = _make_client(repository)
    resp = client.get("/production/jobs/nope")
    assert resp.status_code == 404
