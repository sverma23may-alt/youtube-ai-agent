"""Repository for upload jobs and records.

Follows the existing repository pattern: thin persistence layer over SQLAlchemy
models with mapping helpers. Extends the base Repository pattern.
"""

from __future__ import annotations

import json
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.upload_job import (
    UploadJob,
    UploadRecord,
    UploadMetadata,
    UploadResult,
    UploadStatus,
    PrivacyStatus,
)
from ..db.models import UploadJobModel, UploadRecordModel
from ..db.repository import Repository


def _to_job_model(job: UploadJob) -> UploadJobModel:
    return UploadJobModel(
        id=job.id,
        package_id=job.package_id,
        status=job.status.value,
        metadata_json=json.dumps(job.metadata.model_dump(mode="json")),
        provider=job.provider,
        result_json=json.dumps(job.result.model_dump(mode="json")) if job.result else None,
        error=job.error,
        progress=job.progress,
        attempts=job.attempts,
        created_at=job.created_at,
        updated_at=job.updated_at,
        completed_at=job.completed_at,
    )


def _from_job_model(model: UploadJobModel) -> UploadJob:
    try:
        metadata = UploadMetadata(**json.loads(model.metadata_json or "{}"))
    except (json.JSONDecodeError, TypeError):
        metadata = UploadMetadata()
    try:
        result = UploadResult(**json.loads(model.result_json)) if model.result_json else None
    except (json.JSONDecodeError, TypeError):
        result = None
    return UploadJob(
        id=model.id,
        package_id=model.package_id,
        status=UploadStatus(model.status),
        metadata=metadata,
        provider=model.provider,
        result=result,
        error=model.error,
        progress=model.progress,
        attempts=model.attempts,
        created_at=model.created_at,
        updated_at=model.updated_at,
        completed_at=model.completed_at,
    )


def _to_record_model(record: UploadRecord) -> UploadRecordModel:
    return UploadRecordModel(
        id=record.id,
        job_id=record.job_id,
        package_id=record.package_id,
        provider=record.provider,
        status=record.status.value,
        video_id=record.video_id,
        url=record.url,
        metadata_json=json.dumps(record.metadata.model_dump(mode="json")),
        error=record.error,
        duration_seconds=record.duration_seconds,
        created_at=record.created_at,
    )


def _from_record_model(model: UploadRecordModel) -> UploadRecord:
    try:
        metadata = UploadMetadata(**json.loads(model.metadata_json or "{}"))
    except (json.JSONDecodeError, TypeError):
        metadata = UploadMetadata()
    return UploadRecord(
        id=model.id,
        job_id=model.job_id,
        package_id=model.package_id,
        provider=model.provider,
        status=UploadStatus(model.status),
        video_id=model.video_id,
        url=model.url,
        metadata=metadata,
        error=model.error,
        duration_seconds=model.duration_seconds,
        created_at=model.created_at,
    )


class UploadRepository(Repository):
    """Persistence boundary for upload jobs and records."""

    def save_job(self, job: UploadJob) -> UploadJob:
        """Insert or update a job and return the stored representation."""
        session = self._new_session()
        try:
            existing = session.get(UploadJobModel, job.id)
            model = _to_job_model(job)
            if existing is None:
                session.add(model)
            else:
                for key, value in vars(model).items():
                    if key != "_sa_instance_state":
                        setattr(existing, key, value)
            session.commit()
            stored = session.get(UploadJobModel, job.id)
            return _from_job_model(stored)
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_job(self, job_id: str) -> UploadJob | None:
        """Return a job by id."""
        session = self._new_session()
        try:
            row = session.get(UploadJobModel, job_id)
            return _from_job_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_jobs(self, limit: int = 100) -> list[UploadJob]:
        """Return recent jobs ordered by creation time."""
        session = self._new_session()
        try:
            rows = (
                session.query(UploadJobModel)
                .order_by(UploadJobModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_job_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def save_record(self, record: UploadRecord) -> UploadRecord:
        """Persist an upload record and return the stored representation."""
        session = self._new_session()
        try:
            model = _to_record_model(record)
            session.add(model)
            session.commit()
            session.refresh(model)
            return _from_record_model(model)
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_record(self, record_id: str) -> UploadRecord | None:
        """Return a record by id."""
        session = self._new_session()
        try:
            row = session.get(UploadRecordModel, record_id)
            return _from_record_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_record_by_job_id(self, job_id: str) -> UploadRecord | None:
        """Return the record for a given job id."""
        session = self._new_session()
        try:
            row = (
                session.query(UploadRecordModel)
                .filter(UploadRecordModel.job_id == job_id)
                .first()
            )
            return _from_record_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_records(self, limit: int = 100) -> list[UploadRecord]:
        """Return recent records ordered by creation time."""
        session = self._new_session()
        try:
            rows = (
                session.query(UploadRecordModel)
                .order_by(UploadRecordModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_record_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()
