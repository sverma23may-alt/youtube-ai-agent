"""Session factory helper bound to a Database instance."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker


def make_session_factory(database: "object") -> sessionmaker[Session]:
    """Return a sessionmaker bound to the database engine.

    Imported lazily to avoid a hard sqlalchemy import cycle at module load.
    """
    from .session import Database

    if not isinstance(database, Database):
        raise TypeError("session factory requires a Database instance")
    return sessionmaker(bind=database.engine, expire_on_commit=False)
