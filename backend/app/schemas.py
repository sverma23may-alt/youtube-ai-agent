"""Domain schemas for the YouTube AI Agent.

These are the stable contracts shared between agents, the orchestrator, the
repository, and the REST API. They are framework-agnostic (Pydantic) so the
React frontend and FastAPI layer agree on the same shapes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class CompetitionLevel(str, Enum):
    """Market competition classification for a candidate topic."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class ResearchResult(BaseModel):
    """A normalized candidate video topic produced by a research provider.

    Every provider (Google Trends, YouTube Search, Google News, and any future
    provider such as Reddit, RSS, or X) must normalize its output into this
    single common schema.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    source: str
    category: str = "general"
    trend_score: int = Field(ge=0, le=100, description="Popularity/trend strength from 0 to 100.")
    competition: CompetitionLevel = CompetitionLevel.UNKNOWN
    published_at: datetime | None = None
    url: str = ""
    summary: str = ""
    extra: dict[str, Any] = Field(default_factory=dict)


class VideoType(str, Enum):
    """Type of video recommended by the Planning Agent."""

    SHORT = "Short"
    LONG = "Long"


class ContentPlan(BaseModel):
    """Structured content plan produced by the Planning Agent."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    topic: str
    priority: int = Field(ge=0, le=100, description="Overall priority score 0-100.")
    reason: str
    video_type: VideoType = VideoType.SHORT
    estimated_duration: int = Field(ge=0, description="Estimated video length in seconds.")
    audience: str
    recommended_upload_time: str = Field(description="Recommended upload time, HH:MM 24h.")
    source: str | None = None
    url: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExecutionLog(BaseModel):
    """Record of a single orchestration execution for observability."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    stage: str
    started_at: datetime
    ended_at: datetime | None = None
    duration_ms: float | None = None
    status: str = "running"
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
