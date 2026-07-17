"""Repository abstraction for persistence.

The repository isolates all SQLAlchemy access behind a small, testable
interface. Business logic (agents, orchestrator) depends on this interface,
never on the ORM directly, which keeps persistence swappable and unit tests
free of a real database.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Iterator, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..schemas import CompetitionLevel, ContentPlan, ExecutionLog, ResearchResult, VideoType
from .base import Base
from .models import ContentPlanModel, ExecutionLogModel, ResearchResultModel


def _to_research_model(result: ResearchResult, execution_id: str) -> ResearchResultModel:
    return ResearchResultModel(
        id=result.id,
        title=result.title,
        source=result.source,
        category=result.category,
        trend_score=result.trend_score,
        competition=result.competition.value,
        published_at=result.published_at,
        url=result.url,
        summary=result.summary,
        execution_id=execution_id,
    )


def _from_research_model(model: ResearchResultModel) -> ResearchResult:
    return ResearchResult(
        id=model.id,
        title=model.title,
        source=model.source,
        category=model.category,
        trend_score=model.trend_score,
        competition=CompetitionLevel(model.competition),
        published_at=model.published_at,
        url=model.url,
        summary=model.summary,
    )


def _to_plan_model(plan: ContentPlan, execution_id: str | None) -> ContentPlanModel:
    return ContentPlanModel(
        id=plan.id,
        topic=plan.topic,
        priority=plan.priority,
        reason=plan.reason,
        video_type=plan.video_type.value,
        estimated_duration=plan.estimated_duration,
        audience=plan.audience,
        recommended_upload_time=plan.recommended_upload_time,
        source=plan.source,
        url=plan.url,
        research_execution_id=execution_id,
    )


def _from_plan_model(model: ContentPlanModel) -> ContentPlan:
    return ContentPlan(
        topic=model.topic,
        priority=model.priority,
        reason=model.reason,
        video_type=VideoType(model.video_type),
        estimated_duration=model.estimated_duration,
        audience=model.audience,
        recommended_upload_time=model.recommended_upload_time,
        source=model.source,
        url=model.url,
        created_at=model.created_at,
    )


def _to_exec_model(log: ExecutionLog) -> ExecutionLogModel:
    return ExecutionLogModel(
        id=log.id,
        stage=log.stage,
        started_at=log.started_at,
        ended_at=log.ended_at,
        duration_ms=log.duration_ms,
        status=log.status,
        errors=json.dumps(log.errors),
        warnings=json.dumps(log.warnings),
        metadata_json=json.dumps(log.metadata),
    )


def _from_exec_model(model: ExecutionLogModel) -> ExecutionLog:
    return ExecutionLog(
        id=model.id,
        stage=model.stage,
        started_at=model.started_at,
        ended_at=model.ended_at,
        duration_ms=model.duration_ms,
        status=model.status,
        errors=json.loads(model.errors or "[]"),
        warnings=json.loads(model.warnings or "[]"),
        metadata=json.loads(model.metadata_json or "{}"),
    )


class Repository:
    """Persistence boundary for research results, content plans, and logs."""

    def __init__(self, session_factory: type[Session] | Session | None = None) -> None:
        # session_factory may be a Session class/instance; callers manage the
        # session lifecycle. Tests inject a session directly.
        self._session_factory = session_factory

    def _new_session(self) -> Session:
        if self._session_factory is None:
            raise RuntimeError("Repository has no session factory configured")
        if isinstance(self._session_factory, Session):
            return self._session_factory
        return self._session_factory()

    def save_research_results(self, execution_id: str, results: Sequence[ResearchResult]) -> None:
        """Persist a batch of research results under one execution id."""
        session = self._new_session()
        try:
            session.add_all([_to_research_model(r, execution_id) for r in results])
            session.commit()
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_research(self, limit: int = 100) -> list[ResearchResult]:
        """Return the most recent research results."""
        session = self._new_session()
        try:
            rows = (
                session.query(ResearchResultModel)
                .order_by(ResearchResultModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_research_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def save_content_plan(self, plan: ContentPlan, execution_id: str | None = None) -> ContentPlan:
        """Persist a content plan and return the stored representation."""
        session = self._new_session()
        try:
            model = _to_plan_model(plan, execution_id)
            session.add(model)
            session.commit()
            session.refresh(model)
            return _from_plan_model(model)
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_latest_plan(self) -> ContentPlan | None:
        """Return the most recently created content plan, if any."""
        session = self._new_session()
        try:
            row = (
                session.query(ContentPlanModel)
                .order_by(ContentPlanModel.created_at.desc())
                .first()
            )
            return _from_plan_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_plans(self, limit: int = 100) -> list[ContentPlan]:
        """Return recent content plans."""
        session = self._new_session()
        try:
            rows = (
                session.query(ContentPlanModel)
                .order_by(ContentPlanModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_plan_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def save_execution(self, log: ExecutionLog) -> None:
        """Persist or update an execution log record."""
        session = self._new_session()
        try:
            existing = session.get(ExecutionLogModel, log.id)
            model = _to_exec_model(log)
            if existing is None:
                session.add(model)
            else:
                for key, value in vars(model).items():
                    if key != "_sa_instance_state":
                        setattr(existing, key, value)
            session.commit()
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_executions(self, limit: int = 100) -> list[ExecutionLog]:
        """Return recent execution logs."""
        session = self._new_session()
        try:
            rows = (
                session.query(ExecutionLogModel)
                .order_by(ExecutionLogModel.started_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_exec_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()
