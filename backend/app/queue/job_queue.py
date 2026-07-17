"""In-memory / repository-backed production job queue.

The queue is a thin, injectable abstraction over ``JobRepository``. It exposes
enqueue/dequeue/list/get so the worker and API never touch persistence
directly. Because it depends only on the ``JobRepository`` interface, it is
trivially testable with an in-memory repository.
"""

from __future__ import annotations

from typing import Any

from ..logging import ExecutionLogger
from ..models.video_job import JobStatus, VideoJob
from ..repositories.production_repository import JobRepository


class JobQueue:
    """Queue of production jobs backed by a JobRepository."""

    def __init__(self, repository: JobRepository) -> None:
        self._repository = repository

    def enqueue(self, script_id: str, config: dict[str, Any] | None = None) -> VideoJob:
        """Create and persist a new queued job."""
        job = VideoJob(script_id=script_id, status=JobStatus.QUEUED, config=config or {})
        return self._repository.save_job(job)

    def dequeue(self) -> VideoJob | None:
        """Return the next queued job, or None if the queue is empty."""
        for job in self._repository.list_jobs():
            if job.status is JobStatus.QUEUED:
                return job
        return None

    def get(self, job_id: str) -> VideoJob | None:
        """Return a job by id."""
        return self._repository.get_job(job_id)

    def list(self, limit: int = 100) -> list[VideoJob]:
        """Return all jobs (most recent first)."""
        return self._repository.list_jobs(limit)

    def size(self) -> int:
        """Return the number of queued jobs."""
        return sum(1 for j in self._repository.list_jobs() if j.status is JobStatus.QUEUED)
