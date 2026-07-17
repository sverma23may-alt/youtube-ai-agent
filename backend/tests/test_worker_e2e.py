"""End-to-end production integration test (mock agents, real renderer).

Flow: ScriptDocument -> JobQueue -> QueueWorker (real ShortsFactoryRenderer,
MemoryArtifactStorage, mock Asset/Voice/Subtitle agents) -> VideoPackage.

Verifies the produced package contains concrete MP4, thumbnail, subtitle, audio,
and metadata artifacts, the job completes, and progress/stage were recorded.
No network calls; all agents are mocked. This proves the renderer-agnostic
pipeline works with the *real* renderer without coupling to Shorts Factory.
"""

from __future__ import annotations

from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.models.video_job import JobStatus
from app.queue.job_queue import JobQueue
from app.queue.worker import QueueWorker
from app.rendering.renderer import get_renderer
from app.repositories.production_repository import JobRepository, VideoRepository
from app.repositories.script_repository import ScriptRepository
from app.storage.artifact_storage import MemoryArtifactStorage


def _script() -> ScriptDocument:
    return ScriptDocument(
        id="script-e2e",
        title="Top 5 AI Tools",
        hook="Hook line",
        voice_style=VoiceStyle.ENERGETIC,
        estimated_duration=60,
        scenes=[
            ScriptScene(scene=1, duration=10, voiceover="First line", visual_prompt="city", caption="C1"),
            ScriptScene(scene=2, duration=20, voiceover="Second line", visual_prompt="code", caption="C2"),
        ],
        keywords=["ai"],
        hashtags=["#AI"],
        provider="stub",
        model="stub-1",
    )


def _build(job_repo: JobRepository, video_repo: VideoRepository):
    script_repo = ScriptRepository(job_repo._session_factory)
    script_repo.save_script(_script())
    queue = JobQueue(job_repo)
    storage = MemoryArtifactStorage()
    renderer = get_renderer(name="shorts_factory", config={})
    worker = QueueWorker(
        queue=queue,
        job_repository=job_repo,
        video_repository=video_repo,
        renderer=renderer,
        storage=storage,
        config={},
    )
    return queue, worker, storage


def test_end_to_end_produces_full_package(job_repository: JobRepository, video_repository: VideoRepository) -> None:
    queue, worker, storage = _build(job_repository, video_repository)

    job = queue.enqueue("script-e2e")
    processed = worker.process(job, _script())

    # Job lifecycle + progress recorded.
    assert processed.status is JobStatus.COMPLETED
    assert processed.progress == 100.0
    assert processed.stage == "completed"
    assert processed.render_time_ms is not None
    assert processed.worker_id is not None
    assert job_repository.get_job(job.id).status is JobStatus.COMPLETED

    # Package persisted with concrete artifacts.
    packages = video_repository.list_packages()
    assert len(packages) == 1
    pkg = packages[0]
    assert pkg.renderer == "shorts_factory"
    assert pkg.title == "Top 5 AI Tools"

    kinds = {a.kind for a in pkg.artifacts}
    assert "video" in kinds
    assert "thumbnail" in kinds
    assert "subtitle" in kinds
    assert "audio" in kinds

    # Storage actually holds the bytes (real renderer wrote them).
    # Verify by re-saving nothing; instead check the renderer wrote via storage.
    # The renderer stored keys under <job_id>/<title_slug>/...
    stored_keys = list(_collect_keys(storage))
    assert any(k.endswith("video.mp4") for k in stored_keys)
    assert any(k.endswith("thumbnail.jpg") for k in stored_keys)
    assert any(k.endswith("subtitles.srt") for k in stored_keys)
    assert any(k.endswith("metadata.json") for k in stored_keys)
    assert any("audio/scene_" in k for k in stored_keys)


def _collect_keys(storage: MemoryArtifactStorage) -> list[str]:
    return list(storage._store.keys())


def test_end_to_end_run_all_drains_queue(job_repository: JobRepository, video_repository: VideoRepository) -> None:
    queue, worker, _ = _build(job_repository, video_repository)
    queue.enqueue("script-e2e")
    queue.enqueue("script-e2e")
    results = worker.run_all(_script())
    assert len(results) == 2
    assert all(r.status is JobStatus.COMPLETED for r in results)
    assert queue.size() == 0
