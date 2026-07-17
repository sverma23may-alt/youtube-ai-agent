"""Shared pytest fixtures: in-memory database and seeded sample data."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.db.base import Base
from app.db.models import (
    ContentPlanModel,
    ExecutionLogModel,
    ResearchResultModel,
    ScriptDocumentModel,
    UploadJobModel,
    UploadRecordModel,
    VideoJobModel,
    VideoPackageModel,
)
from app.db.repository import Repository
from app.db.session import Database
from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.models.upload_job import UploadJob, UploadRecord, UploadMetadata, UploadResult, UploadStatus, PrivacyStatus
from app.repositories.script_repository import ScriptRepository
from app.repositories.production_repository import JobRepository, VideoRepository
from app.repositories.upload_repository import UploadRepository
from app.schemas import CompetitionLevel, ContentPlan, ResearchResult, VideoType


@pytest.fixture
def db() -> Database:
    """In-memory SQLite database (fresh per test)."""
    database = Database("sqlite:///:memory:")
    Base.metadata.create_all(database.engine)
    yield database
    database.dispose()


@pytest.fixture
def repository(db: Database) -> Repository:
    """Repository bound to an in-memory database."""
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=db.engine, expire_on_commit=False)
    return Repository(factory)


@pytest.fixture
def script_repository(db: Database) -> ScriptRepository:
    """ScriptRepository bound to an in-memory database."""
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=db.engine, expire_on_commit=False)
    return ScriptRepository(factory)


@pytest.fixture
def job_repository(db: Database) -> JobRepository:
    """JobRepository bound to an in-memory database."""
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=db.engine, expire_on_commit=False)
    return JobRepository(factory)


@pytest.fixture
def video_repository(db: Database) -> VideoRepository:
    """VideoRepository bound to an in-memory database."""
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=db.engine, expire_on_commit=False)
    return VideoRepository(factory)


@pytest.fixture
def upload_repository(db: Database) -> UploadRepository:
    """UploadRepository bound to an in-memory database."""
    from sqlalchemy.orm import sessionmaker

    factory = sessionmaker(bind=db.engine, expire_on_commit=False)
    return UploadRepository(factory)


@pytest.fixture
def sample_upload_metadata() -> UploadMetadata:
    """A representative upload metadata."""
    return UploadMetadata(
        title="Top 5 AI Coding Tools",
        description="We review the top 5 AI coding tools for 2026.",
        tags=["AI", "coding", "tools", "2026"],
        privacy_status=PrivacyStatus.UNLISTED,
        category_id="28",  # Science & Technology
    )


@pytest.fixture
def sample_upload_job(sample_upload_metadata: UploadMetadata) -> UploadJob:
    """A representative upload job."""
    return UploadJob(
        package_id="pkg-1",
        metadata=sample_upload_metadata,
        provider="youtube",
    )


@pytest.fixture
def sample_upload_record(sample_upload_job: UploadJob) -> UploadRecord:
    """A representative upload record."""
    return UploadRecord(
        job_id=sample_upload_job.id,
        package_id=sample_upload_job.package_id,
        provider="youtube",
        status=UploadStatus.COMPLETED,
        video_id="dQw4w9WgXcQ",
        url="https://youtu.be/dQw4w9WgXcQ",
        metadata=sample_upload_job.metadata,
    )


@pytest.fixture
def sample_results() -> list[ResearchResult]:
    """Three normalized research results, including a duplicate title."""
    return [
        ResearchResult(
            title="AI automation for YouTube creators",
            source="google_trends",
            category="tech",
            trend_score=92,
            competition=CompetitionLevel.LOW,
            published_at=datetime.now(timezone.utc),
            url="https://example.com/1",
            summary="Rising interest in AI automation.",
        ),
        ResearchResult(
            title="Best smartphone 2026 review",
            source="youtube_search",
            category="tech",
            trend_score=70,
            competition=CompetitionLevel.HIGH,
            url="https://example.com/2",
            summary="High competition review niche.",
        ),
        ResearchResult(
            title="AI automation for YouTube creators",
            source="google_news",
            category="news",
            trend_score=80,
            competition=CompetitionLevel.MEDIUM,
            url="https://example.com/3",
            summary="News coverage of AI automation.",
        ),
    ]


@pytest.fixture
def sample_plan() -> ContentPlan:
    """A representative content plan."""
    return ContentPlan(
        topic="AI automation for YouTube creators",
        priority=88,
        reason="Strong trend with low competition.",
        video_type=VideoType.SHORT,
        estimated_duration=60,
        audience="Tech creators and viewers",
        recommended_upload_time="18:00",
        source="google_trends",
        url="https://example.com/1",
    )


@pytest.fixture
def sample_script() -> ScriptDocument:
    """A representative script document."""
    return ScriptDocument(
        plan_id="plan-1",
        title="AI automation for YouTube creators",
        hook="Did you know AI automation is changing everything in 2026?",
        intro="Today we break down the top tools.",
        body="Tool one saves hours...",
        cta="Like and subscribe for more!",
        voice_style=VoiceStyle.ENERGETIC,
        estimated_duration=60,
        scenes=[
            ScriptScene(scene=1, duration=10, voiceover="Hook line", visual_prompt="B-roll", caption="AI automation"),
            ScriptScene(scene=2, duration=20, voiceover="Intro", visual_prompt="Screen", caption="Top tools"),
        ],
        keywords=["AI", "automation", "YouTube"],
        hashtags=["#AI", "#YouTube"],
        provider="nemotron",
        model="nemotron-1",
    )

