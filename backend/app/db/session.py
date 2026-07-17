"""Database engine and session management.

The engine is constructed from a connection URL so development can use SQLite
and production can use PostgreSQL by swapping the URL only.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .base import Base


class Database:
    """Thin database service managing the engine and session factory."""

    def __init__(self, database_url: str = "sqlite:///./youtube_agent.db") -> None:
        self._database_url = database_url
        connect_args: dict[str, Any] = {}
        engine_kwargs: dict[str, Any] = {"future": True}
        if database_url.startswith("sqlite"):
            # Allow use across threads (FastAPI/uvicorn) with SQLite.
            connect_args = {"check_same_thread": False}
            # A shared in-memory database requires a single connection pool.
            if ":memory:" in database_url:
                engine_kwargs["poolclass"] = StaticPool
        self._engine: Engine = create_engine(
            database_url, connect_args=connect_args, **engine_kwargs
        )
        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)

    @property
    def engine(self) -> Engine:
        """Return the underlying SQLAlchemy engine."""
        return self._engine

    def create_all(self) -> None:
        """Create all tables (idempotent)."""
        Base.metadata.create_all(self._engine)

    def drop_all(self) -> None:
        """Drop all tables (used by tests)."""
        Base.metadata.drop_all(self._engine)

    def session(self) -> Session:
        """Return a new session instance."""
        return self._session_factory()

    def dispose(self) -> None:
        """Dispose the engine connection pool."""
        self._engine.dispose()


def get_engine(database_url: str = "sqlite:///./youtube_agent.db") -> Engine:
    """Convenience factory used by the repository default engine."""
    connect_args: dict[str, Any] = {}
    engine_kwargs: dict[str, Any] = {"future": True}
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        if ":memory:" in database_url:
            engine_kwargs["poolclass"] = StaticPool
    return create_engine(database_url, connect_args=connect_args, **engine_kwargs)


def init_models(database_url: str = "sqlite:///./youtube_agent.db") -> None:
    """Create all tables for the given URL."""
    engine = get_engine(database_url)
    Base.metadata.create_all(engine)
    engine.dispose()
