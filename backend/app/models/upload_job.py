"""Domain models for YouTube upload jobs and results.

A ``UploadJob`` represents a queued or in-progress upload request derived from a
``VideoPackage``. An ``UploadRecord`` is the immutable record of a completed
(or failed) upload attempt, including the YouTube video ID and URL.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class UploadStatus(str, Enum):
    """Lifecycle state of an upload job."""

    QUEUED = "queued"
    UPLOADING = "uploading"
    PROCESSING = "processing"      # YouTube post-upload processing
    COMPLETED = "completed"
    FAILED = "failed"


class PrivacyStatus(str, Enum):
    """YouTube video privacy setting."""

    PRIVATE = "private"
    UNLISTED = "unlisted"
    PUBLIC = "public"


class UploadMetadata(BaseModel):
    """User-supplied metadata for a YouTube upload."""

    title: str = Field(..., max_length=100, description="Video title (max 100 chars).")
    description: str = Field(default="", max_length=5000, description="Video description.")
    tags: list[str] = Field(default_factory=list, description="Comma-separated tags (max 500 chars total).")
    privacy_status: PrivacyStatus = PrivacyStatus.UNLISTED
    category_id: str = Field(default="22", description="YouTube category ID (default: People & Blogs).")
    playlist_id: str | None = Field(default=None, description="Optional playlist to add video to.")
    notify_subscribers: bool = True
    made_for_kids: bool = False


class UploadResult(BaseModel):
    """Result returned by an UploadProvider after a successful upload."""

    platform: str = Field(default="youtube", description="Platform identifier.")
    video_id: str = Field(..., description="YouTube video ID.")
    url: str = Field(..., description="Watch URL (https://youtu.be/<id>).")
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    raw_response: dict[str, Any] = Field(default_factory=dict, description="Raw API response for audit.")


class UploadJob(BaseModel):
    """A queued or in-progress upload job linked to a VideoPackage."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    package_id: str = Field(..., description="Source VideoPackage ID.")
    status: UploadStatus = UploadStatus.QUEUED
    metadata: UploadMetadata = Field(default_factory=UploadMetadata)
    provider: str = "youtube"
    result: UploadResult | None = None
    error: str | None = None
    progress: float = Field(default=0.0, ge=0.0, le=100.0, description="Upload progress 0-100.")
    attempts: int = Field(default=0, ge=0, description="Number of upload attempts.")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None

    def mark_uploading(self) -> None:
        self.status = UploadStatus.UPLOADING
        self.updated_at = datetime.now(timezone.utc)

    def mark_processing(self) -> None:
        self.status = UploadStatus.PROCESSING
        self.updated_at = datetime.now(timezone.utc)

    def mark_completed(self, result: UploadResult) -> None:
        self.status = UploadStatus.COMPLETED
        self.result = result
        self.progress = 100.0
        self.updated_at = datetime.now(timezone.utc)
        self.completed_at = datetime.now(timezone.utc)

    def mark_failed(self, error: str) -> None:
        self.status = UploadStatus.FAILED
        self.error = error
        self.updated_at = datetime.now(timezone.utc)
        self.completed_at = datetime.now(timezone.utc)


class UploadRecord(BaseModel):
    """Immutable record of a finished upload attempt for audit/history."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    job_id: str
    package_id: str
    provider: str
    status: UploadStatus
    video_id: str | None = None
    url: str | None = None
    metadata: UploadMetadata
    error: str | None = None
    duration_seconds: float | None = Field(default=None, description="Total upload time.")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))