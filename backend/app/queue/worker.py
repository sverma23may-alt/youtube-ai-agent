"""Production queue worker.

The worker pulls jobs from the ``JobQueue`` and runs the full renderer-agnostic
production pipeline:

    Asset Agent -> Voice Agent -> Subtitle Agent -> Renderer -> Artifact Storage

It depends only on injected abstractions (agents, renderer, storage, repos), so
it runs identically inside an API request (Sprint 4.1) or behind a real
background worker (Sprint 4.2). The renderer receives a fully assembled
``ProductionContext`` and writes through the injected ``ArtifactStorage``; the
worker never names a specific renderer implementation.

Status transitions: queued -> running -> completed/failed. Failed jobs are
retried up to ``production.max_retries`` attempts, then marked failed. Progress,
current stage/scene, worker id, and render time are recorded on the job.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from ..agents.asset_agent import AssetAgent
from ..agents.subtitle_agent import SubtitleAgent
from ..agents.voice_agent import VoiceAgent
from ..logging import ExecutionLogger
from ..models.production_artifacts import ProductionContext
from ..models.script_document import ScriptDocument
from ..models.video_job import JobStatus, VideoJob
from ..queue.job_queue import JobQueue
from ..rendering.renderer import RendererUnavailable, VideoRenderer, get_renderer
from ..repositories.production_repository import JobRepository, VideoRepository
from ..storage.artifact_storage import ArtifactStorage, get_storage


class QueueWorker:
    """Process production jobs through the agent + renderer pipeline."""

    def __init__(
        self,
        queue: JobQueue,
        job_repository: JobRepository,
        video_repository: VideoRepository,
        asset_agent: AssetAgent | None = None,
        voice_agent: VoiceAgent | None = None,
        subtitle_agent: SubtitleAgent | None = None,
        renderer: VideoRenderer | None = None,
        storage: ArtifactStorage | None = None,
        worker_id: str | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._queue = queue
        self._job_repository = job_repository
        self._video_repository = video_repository
        self._asset_agent = asset_agent or AssetAgent(config=config)
        self._voice_agent = voice_agent or VoiceAgent(config=config)
        self._subtitle_agent = subtitle_agent or SubtitleAgent(config=config)
        self._renderer = renderer or get_renderer(config=config)
        self._storage = storage or get_storage(config=config)
        self._worker_id = worker_id or f"worker-{uuid.uuid4().hex[:8]}"
        self._config = config or {}
        self._max_retries = int(self._config.get("production.max_retries", 1) or 1)

    # --- public API -------------------------------------------------------

    def process(self, job: VideoJob, script: ScriptDocument) -> VideoJob:
        """Run the full pipeline for one job and persist results/status."""
        logger = ExecutionLogger("video_production", self._video_repository)
        logger.add_metadata("job_id", job.id)
        logger.add_metadata("renderer", self._renderer.name)
        logger.add_metadata("worker_id", self._worker_id)
        attempts = job.attempts + 1
        try:
            self._mark_running(job, attempts)
            logger.add_metadata("attempt", attempts)

            context = self._build_context(job, script)

            start = datetime.now(timezone.utc)
            package = self._renderer.render(job, script, context, self._storage)
            render_ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000.0

            stored = self._video_repository.save_package(package)

            job.status = JobStatus.COMPLETED
            job.stage = "completed"
            job.progress = 100.0
            job.error = None
            job.render_time_ms = round(render_ms, 2)
            job.updated_at = self._now()
            self._job_repository.save_job(job)

            logger.add_metadata("package_id", stored.id)
            logger.add_metadata("render_time_ms", job.render_time_ms)
            logger.finish("completed")
            return job
        except RendererUnavailable as exc:
            return self._fail_or_retry(job, exc.reason, logger)
        except Exception as exc:
            return self._fail_or_retry(job, str(exc), logger)

    def run_once(self, script: ScriptDocument) -> VideoJob | None:
        """Process the next queued job, if any."""
        job = self._queue.dequeue()
        if job is None:
            return None
        return self.process(job, script)

    def run_all(self, script: ScriptDocument) -> list[VideoJob]:
        """Process every queued job until the queue is empty."""
        processed: list[VideoJob] = []
        while True:
            job = self._queue.dequeue()
            if job is None:
                break
            processed.append(self.process(job, script))
        return processed

    # --- pipeline internals -----------------------------------------------

    def _build_context(self, job: VideoJob, script: ScriptDocument) -> ProductionContext:
        self._set_progress(job, "asset", 5)
        assets = self._asset_agent.generate(script)

        self._set_progress(job, "voice", 35)
        voices = self._voice_agent.generate(script)
        for idx, _scene in enumerate(script.scenes, start=1):
            self._set_progress(job, "voice", 35 + int(20 * idx / max(1, len(script.scenes))), idx)

        self._set_progress(job, "subtitle", 65)
        subtitles = self._subtitle_agent.generate(script, voices)

        self._set_progress(job, "render", 85)
        return ProductionContext(assets=assets, voices=voices, subtitles=subtitles)

    # --- status helpers ---------------------------------------------------

    def _mark_running(self, job: VideoJob, attempts: int) -> None:
        job.status = JobStatus.RUNNING
        job.stage = "running"
        job.attempts = attempts
        job.worker_id = self._worker_id
        job.updated_at = self._now()
        self._job_repository.save_job(job)

    def _set_progress(self, job: VideoJob, stage: str, progress: float, scene: int = 0) -> None:
        job.stage = stage
        job.progress = progress
        job.current_scene = scene
        job.updated_at = self._now()
        self._job_repository.save_job(job)

    def _fail_or_retry(self, job: VideoJob, reason: str, logger: ExecutionLogger) -> VideoJob:
        if job.attempts < self._max_retries:
            job.status = JobStatus.QUEUED
            job.stage = "queued"
            job.error = reason
            job.updated_at = self._now()
            self._job_repository.save_job(job)
            logger.warning(f"job failed (attempt {job.attempts}), will retry: {reason}")
            logger.finish("failed")
            return job
        job.status = JobStatus.FAILED
        job.stage = "failed"
        job.error = reason
        job.updated_at = self._now()
        self._job_repository.save_job(job)
        logger.error(reason)
        logger.finish("failed")
        return job

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)
