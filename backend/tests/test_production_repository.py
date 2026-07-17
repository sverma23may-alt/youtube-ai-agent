"""Unit tests for the production repositories (in-memory SQLite)."""

from __future__ import annotations

from app.models.video_job import ArtifactRef, JobStatus, VideoJob, VideoPackage
from app.repositories.production_repository import JobRepository, VideoRepository
from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle


def _job(script_id: str = "script-1") -> VideoJob:
    return VideoJob(script_id=script_id, status=JobStatus.QUEUED, config={"quality": "high"})


def _package(job_id: str = "job-1", script_id: str = "script-1") -> VideoPackage:
    return VideoPackage(
        job_id=job_id,
        script_id=script_id,
        renderer="shorts_factory_mock",
        title="Demo",
        duration_seconds=60,
        artifacts=[ArtifactRef(kind="video", path="artifacts/x.mp4", url="/x.mp4", content_type="video/mp4")],
    )


def test_job_save_and_get(job_repository: JobRepository) -> None:
    job = job_repository.save_job(_job())
    fetched = job_repository.get_job(job.id)
    assert fetched is not None
    assert fetched.script_id == "script-1"
    assert fetched.status is JobStatus.QUEUED
    assert fetched.config == {"quality": "high"}


def test_job_update_status(job_repository: JobRepository) -> None:
    job = job_repository.save_job(_job())
    job.status = JobStatus.DONE
    job.error = None
    updated = job_repository.save_job(job)
    assert updated.status is JobStatus.DONE
    assert job_repository.get_job(job.id).status is JobStatus.DONE


def test_job_list_returns_recent_first(job_repository: JobRepository) -> None:
    a = job_repository.save_job(_job("s1"))
    b = job_repository.save_job(_job("s2"))
    jobs = job_repository.list_jobs()
    assert jobs[0].id == b.id
    assert len(jobs) == 2


def test_package_save_and_get(video_repository: VideoRepository) -> None:
    pkg = video_repository.save_package(_package())
    fetched = video_repository.get_package(pkg.id)
    assert fetched is not None
    assert fetched.title == "Demo"
    assert fetched.duration_seconds == 60
    assert len(fetched.artifacts) == 1
    assert fetched.artifacts[0].kind == "video"


def test_package_list(video_repository: VideoRepository) -> None:
    video_repository.save_package(_package("j1"))
    video_repository.save_package(_package("j2"))
    assert len(video_repository.list_packages()) == 2
