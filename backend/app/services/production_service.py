"""Production Service.

Thin service-layer facade over the job queue, worker, and repositories. Keeps
the production orchestration out of API routes. The service enqueues jobs from
a source script and exposes job/package retrieval. Processing a job requires
the source ``ScriptDocument``; the service fetches it from the script
repository so callers only pass ids.
"""

from __future__ import annotations

from typing import Any

from ..models.script_document import ScriptDocument
from ..models.video_job import VideoJob, VideoPackage
from ..queue.job_queue import JobQueue
from ..queue.worker import QueueWorker
from ..repositories.production_repository import JobRepository, VideoRepository
from ..repositories.script_repository import ScriptRepository


class ProductionService:
    """Enqueue and process video production jobs."""

    def __init__(
        self,
        queue: JobQueue,
        job_repository: JobRepository,
        video_repository: VideoRepository,
        script_repository: ScriptRepository,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._queue = queue
        self._job_repository = job_repository
        self._video_repository = video_repository
        self._script_repository = script_repository
        self._config = config or {}

    def enqueue(self, script_id: str, config: dict[str, Any] | None = None) -> VideoJob:
        """Create a queued production job for the given script id."""
        return self._queue.enqueue(script_id, config)

    def enqueue_latest(self, config: dict[str, Any] | None = None) -> VideoJob:
        """Create a queued job for the most recent script."""
        script = self._script_repository.get_latest_script()
        if script is None:
            raise ValueError("No script available to produce. Generate a script first.")
        return self._queue.enqueue(script.id, config)

    def get_job(self, job_id: str) -> VideoJob | None:
        """Return a job by id."""
        return self._job_repository.get_job(job_id)

    def list_jobs(self, limit: int = 100) -> list[VideoJob]:
        """Return recent jobs."""
        return self._job_repository.list_jobs(limit)

    def list_packages(self, limit: int = 100) -> list[VideoPackage]:
        """Return recent produced packages."""
        return self._video_repository.list_packages(limit)

    def get_package(self, package_id: str) -> VideoPackage | None:
        """Return a package by id."""
        return self._video_repository.get_package(package_id)

    def process_job(self, job_id: str) -> VideoJob:
        """Render a specific job, fetching its source script."""
        job = self._job_repository.get_job(job_id)
        if job is None:
            raise ValueError(f"Job '{job_id}' not found.")
        script = self._fetch_script(job.script_id)
        worker = self._worker()
        return worker.process(job, script)

    def process_next(self) -> VideoJob | None:
        """Render the next queued job, if any."""
        job = self._queue.dequeue()
        if job is None:
            return None
        script = self._fetch_script(job.script_id)
        return self._worker().process(job, script)

    def _fetch_script(self, script_id: str) -> ScriptDocument:
        script = self._script_repository.get_script(script_id)
        if script is None:
            raise ValueError(f"Script '{script_id}' not found.")
        return script

    def _worker(self) -> QueueWorker:
        from ..agents.asset_agent import AssetAgent
        from ..agents.subtitle_agent import SubtitleAgent
        from ..agents.voice_agent import VoiceAgent
        from ..rendering.renderer import get_renderer
        from ..storage.artifact_storage import get_storage

        return QueueWorker(
            queue=self._queue,
            job_repository=self._job_repository,
            video_repository=self._video_repository,
            asset_agent=AssetAgent(config=self._config),
            voice_agent=VoiceAgent(config=self._config),
            subtitle_agent=SubtitleAgent(config=self._config),
            renderer=get_renderer(config=self._config),
            storage=get_storage(config=self._config),
            config=self._config,
        )
