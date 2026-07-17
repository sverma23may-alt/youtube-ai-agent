"""Video production repositories.

``JobRepository`` and ``VideoRepository`` follow the existing Sprint 2/3
repository pattern: each extends the base ``Repository`` and owns its table's
mapping helpers and persistence methods. The queue and worker depend on these
abstractions, never on the ORM directly.
"""

from __future__ import annotations

import json
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import VideoJobModel, VideoPackageModel
from ..db.repository import Repository
from ..models.video_job import ArtifactRef, JobStatus, VideoJob, VideoPackage


# --- mapping helpers --------------------------------------------------------

def _to_job_model(job: VideoJob) -> VideoJobModel:
    return VideoJobModel(
        id=job.id,
        script_id=job.script_id,
        status=job.status.value,
        stage=job.stage,
        current_scene=job.current_scene,
        progress=job.progress,
        worker_id=job.worker_id,
        attempts=job.attempts,
        render_time_ms=job.render_time_ms,
        config_json=json.dumps(job.config),
        error=job.error,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _from_job_model(model: VideoJobModel) -> VideoJob:
    return VideoJob(
        id=model.id,
        script_id=model.script_id,
        status=JobStatus(model.status),
        stage=model.stage,
        current_scene=model.current_scene,
        progress=model.progress,
        worker_id=model.worker_id,
        attempts=model.attempts,
        render_time_ms=model.render_time_ms,
        config=json.loads(model.config_json or "{}"),
        error=model.error,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _to_package_model(pkg: VideoPackage) -> VideoPackageModel:
    return VideoPackageModel(
        id=pkg.id,
        job_id=pkg.job_id,
        script_id=pkg.script_id,
        renderer=pkg.renderer,
        title=pkg.title,
        duration_seconds=pkg.duration_seconds,
        artifacts_json=json.dumps([a.model_dump(mode="json") for a in pkg.artifacts]),
        created_at=pkg.created_at,
    )


def _from_package_model(model: VideoPackageModel) -> VideoPackage:
    try:
        artifacts = [ArtifactRef(**a) for a in json.loads(model.artifacts_json or "[]")]
    except (json.JSONDecodeError, TypeError):
        artifacts = []
    return VideoPackage(
        id=model.id,
        job_id=model.job_id,
        script_id=model.script_id,
        renderer=model.renderer,
        title=model.title,
        duration_seconds=model.duration_seconds,
        artifacts=artifacts,
        created_at=model.created_at,
    )


class JobRepository(Repository):
    """Persistence boundary for production jobs."""

    def save_job(self, job: VideoJob) -> VideoJob:
        """Insert or update a job and return the stored representation."""
        session = self._new_session()
        try:
            existing = session.get(VideoJobModel, job.id)
            model = _to_job_model(job)
            if existing is None:
                session.add(model)
            else:
                for key, value in vars(model).items():
                    if key != "_sa_instance_state":
                        setattr(existing, key, value)
            session.commit()
            stored = session.get(VideoJobModel, job.id)
            return _from_job_model(stored)
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_job(self, job_id: str) -> VideoJob | None:
        """Return a job by id."""
        session = self._new_session()
        try:
            row = session.get(VideoJobModel, job_id)
            return _from_job_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_jobs(self, limit: int = 100) -> list[VideoJob]:
        """Return recent jobs ordered by creation time."""
        session = self._new_session()
        try:
            rows = (
                session.query(VideoJobModel)
                .order_by(VideoJobModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_job_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()


class VideoRepository(Repository):
    """Persistence boundary for produced video packages."""

    def save_package(self, pkg: VideoPackage) -> VideoPackage:
        """Persist a produced package and return the stored representation."""
        session = self._new_session()
        try:
            model = _to_package_model(pkg)
            session.add(model)
            session.commit()
            session.refresh(model)
            return _from_package_model(model)
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_package(self, package_id: str) -> VideoPackage | None:
        """Return a package by id."""
        session = self._new_session()
        try:
            row = session.get(VideoPackageModel, package_id)
            return _from_package_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_packages(self, limit: int = 100) -> list[VideoPackage]:
        """Return recent packages ordered by creation time."""
        session = self._new_session()
        try:
            rows = (
                session.query(VideoPackageModel)
                .order_by(VideoPackageModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_package_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()
