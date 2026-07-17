"""Unit tests for the JobQueue and QueueWorker (no real rendering)."""

from __future__ import annotations

from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.models.video_job import JobStatus, VideoJob
from app.queue.job_queue import JobQueue
from app.queue.worker import QueueWorker
from app.rendering.renderer import get_renderer
from app.repositories.production_repository import JobRepository, VideoRepository
from app.repositories.script_repository import ScriptRepository


def _script() -> ScriptDocument:
    return ScriptDocument(
        title="Top 5 AI Tools",
        hook="Hook",
        voice_style=VoiceStyle.ENERGETIC,
        estimated_duration=60,
        scenes=[ScriptScene(scene=1, duration=10, voiceover="v", visual_prompt="p", caption="c")],
        keywords=["ai"],
        hashtags=["#AI"],
        provider="stub",
        model="stub-1",
    )


def test_queue_enqueue_and_dequeue(job_repository: JobRepository) -> None:
    queue = JobQueue(job_repository)
    job = queue.enqueue("script-9")
    assert job.status is JobStatus.QUEUED
    assert queue.size() == 1
    fetched = queue.dequeue()
    assert fetched is not None and fetched.id == job.id
    # dequeue is read-only; the job stays queued until processed.
    assert queue.size() == 1


def test_worker_processes_job_to_done(
    job_repository: JobRepository,
    video_repository: VideoRepository,
) -> None:
    queue = JobQueue(job_repository)
    script_repo = ScriptRepository(job_repository._session_factory)
    script = _script()
    script.id = "script-1"
    script_repo.save_script(script)

    job = queue.enqueue("script-1")
    worker = QueueWorker(queue, job_repository, video_repository, renderer=get_renderer(config={}))
    processed = worker.process(job, script)

    assert processed.status is JobStatus.DONE
    assert job_repository.get_job(job.id).status is JobStatus.DONE
    pkg = video_repository.list_packages()
    assert len(pkg) == 1
    assert pkg[0].renderer == "shorts_factory_mock"
    assert pkg[0].artifacts  # mock produced artifact refs


def test_worker_run_once_and_run_all(
    job_repository: JobRepository,
    video_repository: VideoRepository,
) -> None:
    queue = JobQueue(job_repository)
    script_repo = ScriptRepository(job_repository._session_factory)
    script = _script()
    script.id = "script-1"
    script_repo.save_script(script)
    queue.enqueue("script-1")
    queue.enqueue("script-1")

    worker = QueueWorker(queue, job_repository, video_repository, renderer=get_renderer(config={}))
    first = worker.run_once(script)
    assert first is not None and first.status is JobStatus.DONE
    second = worker.run_once(script)
    assert second is not None and second.status is JobStatus.DONE
    assert worker.run_once(script) is None  # queue empty now

    queue.enqueue("script-1")
    queue.enqueue("script-1")
    all_processed = worker.run_all(script)
    assert len(all_processed) == 2
    assert all(p.status is JobStatus.DONE for p in all_processed)


def test_renderer_factory_defaults_to_mock() -> None:
    renderer = get_renderer(config={})
    assert renderer.name == "shorts_factory_mock"
