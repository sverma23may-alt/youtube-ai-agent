"""Domain models for video production jobs and their resulting packages.

A ``VideoJob`` is a unit of queued production work derived from a
``ScriptDocument``. A ``VideoPackage`` is the artifact record produced when a
job is rendered (in Sprint 4.1 via a mock renderer; in Sprint 4.2 via the real
Shorts Factory). These are the stable contracts shared between the queue,
worker, repositories, and the REST API.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    """Lifecycle state of a production job.

    ``RUNNING``/``PROCESSING`` and ``COMPLETED``/``DONE`` are equivalent aliases
    (same persisted string) so the dashboard can use the spec wording while
    earlier tests keep referencing ``PROCESSING``/``DONE``.
    """

    QUEUED = "queued"
    RUNNING = "running"
    PROCESSING = "running"  # alias of RUNNING
    COMPLETED = "completed"
    DONE = "completed"  # alias of COMPLETED
    FAILED = "failed"


class VideoJob(BaseModel):
    """A queued request to render a script into a video package."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    script_id: str = Field(description="Source ScriptDocument id.")
    status: JobStatus = JobStatus.QUEUED
    stage: str = Field(default="queued", description="Current pipeline stage.")
    current_scene: int = Field(default=0, ge=0, description="Scene being processed (1-based).")
    progress: float = Field(default=0.0, ge=0.0, le=100.0, description="Overall progress 0-100.")
    worker_id: str | None = Field(default=None, description="Worker that owns this job.")
    attempts: int = Field(default=0, ge=0, description="Number of processing attempts (for retry).")
    render_time_ms: float | None = Field(default=None, description="Last render duration in ms.")
    config: dict[str, Any] = Field(default_factory=dict, description="Renderer/agent options.")
    error: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ArtifactRef(BaseModel):
    """Pointer to a produced artifact (file path or URL)."""

    kind: str = Field(description="Artifact kind: video | thumbnail | subtitle | audio.")
    path: str = Field(default="", description="Local path or storage key.")
    url: str = Field(default="", description="Public URL, if available.")
    content_type: str = Field(default="")


class VideoPackage(BaseModel):
    """The produced video artifact set for a completed job."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    job_id: str = Field(description="Owning VideoJob id.")
    script_id: str = Field(description="Source ScriptDocument id.")
    renderer: str = Field(default="mock", description="Renderer used (audit).")
    title: str = Field(default="")
    duration_seconds: int = Field(default=0, ge=0)
    artifacts: list[ArtifactRef] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
