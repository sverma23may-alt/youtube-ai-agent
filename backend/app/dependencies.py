"""Dependency injection container for the FastAPI application.

Centralizes construction of the database, repository, agents, and orchestrator
so routers stay thin and every component is swappable for tests.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from sqlalchemy.orm import sessionmaker

from fastapi import Depends

from .config import Settings, get_settings
from .db.repository import Repository
from .db.session import Database
from .orchestrator import ContentOrchestrator
from .research.agent import ResearchAgent
from .research.provider import default_providers
from .planning.agent import PlanningAgent
from .repositories.script_repository import ScriptRepository
from .repositories.production_repository import JobRepository, VideoRepository
from .repositories.upload_repository import UploadRepository
from .services.script_service import ScriptService
from .services.production_service import ProductionService
from .services.upload_service import UploadService
from .queue.job_queue import JobQueue


@lru_cache
def get_database() -> Database:
    """Return a cached Database bound to the configured URL."""
    settings = get_settings()
    database = Database(settings.database_url)
    database.create_all()
    return database


def get_repository() -> Repository:
    """FastAPI dependency returning a Repository bound to a session factory."""
    database = get_database()
    factory = sessionmaker(bind=database.engine, expire_on_commit=False)
    return Repository(factory)


def get_orchestrator(repository: Repository = Depends(get_repository)) -> ContentOrchestrator:
    """FastAPI dependency returning a configured orchestrator."""
    settings = get_settings()
    config = settings.as_dict()
    research = ResearchAgent(providers=default_providers(config), config=config)
    planning = PlanningAgent(config=config)
    script_service = get_script_service(repository)
    return ContentOrchestrator(
        research=research,
        planning=planning,
        script=script_service,
        repository=repository,
        config=config,
    )


def get_script_repository(repository: Repository = Depends(get_repository)) -> ScriptRepository:
    """FastAPI dependency returning a Repository exposing script persistence."""
    database = get_database()
    factory = sessionmaker(bind=database.engine, expire_on_commit=False)
    return ScriptRepository(factory)


def get_script_service(repository: Repository = Depends(get_repository)) -> ScriptService:
    """FastAPI dependency returning a configured ScriptService."""
    config = get_settings().as_dict()
    script_repo = get_script_repository(repository)
    return ScriptService(repository=script_repo, config=config)


def get_job_repository(repository: Repository = Depends(get_repository)) -> JobRepository:
    """FastAPI dependency returning a JobRepository sharing the session factory."""
    factory = repository._session_factory
    return JobRepository(factory)


def get_video_repository(repository: Repository = Depends(get_repository)) -> VideoRepository:
    """FastAPI dependency returning a VideoRepository sharing the session factory."""
    factory = repository._session_factory
    return VideoRepository(repository._session_factory)


def get_production_service(repository: Repository = Depends(get_repository)) -> ProductionService:
    """FastAPI dependency returning a configured ProductionService."""
    config = get_settings().as_dict()
    job_repo = get_job_repository(repository)
    video_repo = get_video_repository(repository)
    script_repo = get_script_repository(repository)
    queue = JobQueue(job_repo)
    return ProductionService(
        queue=queue,
        job_repository=job_repo,
        video_repository=video_repo,
        script_repository=script_repo,
        config=config,
    )


def get_config() -> dict[str, Any]:
    """FastAPI dependency returning primitive configuration."""
    return get_settings().as_dict()


def get_upload_repository(repository: Repository = Depends(get_repository)) -> UploadRepository:
    """FastAPI dependency returning an UploadRepository sharing the session factory."""
    factory = repository._session_factory
    return UploadRepository(factory)


def get_upload_service(repository: Repository = Depends(get_repository)) -> UploadService:
    """FastAPI dependency returning a configured UploadService."""
    config = get_settings().as_dict()
    upload_repo = get_upload_repository(repository)
    video_repo = get_video_repository(repository)
    return UploadService(
        job_repository=upload_repo,
        video_repository=video_repo,
        config=config,
    )
