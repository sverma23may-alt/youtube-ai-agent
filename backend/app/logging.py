"""Execution logging for the YouTube AI Agent.

Every orchestration run records its start time, end time, duration, errors,
and warnings. The logger can persist records through a Repository (when
available) while always emitting to the application log.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from loguru import logger

from .schemas import ExecutionLog


class ExecutionLogger:
    """Captures start/end/duration plus errors/warnings for one execution."""

    def __init__(self, stage: str, repository: Any | None = None) -> None:
        self._stage = stage
        self._repository = repository
        self._log = ExecutionLog(
            id=str(uuid4()),
            stage=stage,
            started_at=datetime.now(timezone.utc),
        )

    @property
    def execution_id(self) -> str:
        """Return the execution identifier."""
        return self._log.id

    def warning(self, message: str) -> None:
        """Record a non-fatal warning and emit it."""
        self._log.warnings.append(message)
        logger.warning("[{}] {}", self._stage, message)

    def error(self, message: str) -> None:
        """Record an error and emit it."""
        self._log.errors.append(message)
        logger.error("[{}] {}", self._stage, message)

    def add_metadata(self, key: str, value: Any) -> None:
        """Attach an arbitrary metadata value to the execution."""
        self._log.metadata[key] = value

    def finish(self, status: str = "completed") -> ExecutionLog:
        """Finalize the execution, persist it, and return the record."""
        self._log.ended_at = datetime.now(timezone.utc)
        self._log.duration_ms = (
            self._log.ended_at - self._log.started_at
        ).total_seconds() * 1000.0
        self._log.status = status
        if self._repository is not None:
            try:
                self._repository.save_execution(self._log)
            except Exception as exc:  # pragma: no cover - persistence is best effort
                logger.error("Failed to persist execution log: {}", exc)
        return self._log
