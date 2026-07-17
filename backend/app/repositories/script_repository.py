"""Repository extension for script documents.

Reuses the existing ``Repository`` session-management pattern. Script-specific
mapping helpers and persistence methods live here so the core ``Repository``
stays focused on research/planning while scripts get their own module, as the
Sprint 3 spec requires. A ``ScriptRepository`` is a ``Repository`` and can be
used anywhere the base class is expected.
"""

from __future__ import annotations

import json
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from ..db.models import ScriptDocumentModel
from ..db.repository import Repository


def _to_script_model(doc: ScriptDocument) -> ScriptDocumentModel:
    return ScriptDocumentModel(
        id=doc.id,
        plan_id=doc.plan_id,
        title=doc.title,
        hook=doc.hook,
        intro=doc.intro,
        body=doc.body,
        cta=doc.cta,
        voice_style=doc.voice_style.value,
        estimated_duration=doc.estimated_duration,
        scenes_json=json.dumps([s.model_dump(mode="json") for s in doc.scenes]),
        keywords_json=json.dumps(doc.keywords),
        hashtags_json=json.dumps(doc.hashtags),
        provider=doc.provider,
        model=doc.model,
    )


def _from_script_model(model: ScriptDocumentModel) -> ScriptDocument:
    try:
        scenes = [ScriptScene(**s) for s in json.loads(model.scenes_json or "[]")]
    except (json.JSONDecodeError, TypeError):
        scenes = []
    try:
        keywords = json.loads(model.keywords_json or "[]")
    except (json.JSONDecodeError, TypeError):
        keywords = []
    try:
        hashtags = json.loads(model.hashtags_json or "[]")
    except (json.JSONDecodeError, TypeError):
        hashtags = []
    return ScriptDocument(
        id=model.id,
        plan_id=model.plan_id,
        title=model.title,
        hook=model.hook,
        intro=model.intro,
        body=model.body,
        cta=model.cta,
        voice_style=VoiceStyle(model.voice_style),
        estimated_duration=model.estimated_duration,
        scenes=scenes,
        keywords=keywords,
        hashtags=hashtags,
        provider=model.provider,
        model=model.model,
        created_at=model.created_at,
    )


class ScriptRepository(Repository):
    """Persistence boundary for generated script documents."""

    def save_script(self, doc: ScriptDocument) -> ScriptDocument:
        """Persist a script document and return the stored representation."""
        session = self._new_session()
        try:
            model = _to_script_model(doc)
            session.add(model)
            session.commit()
            session.refresh(model)
            return _from_script_model(model)
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_script(self, script_id: str) -> ScriptDocument | None:
        """Return a script document by id, if it exists."""
        session = self._new_session()
        try:
            row = session.get(ScriptDocumentModel, script_id)
            return _from_script_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def get_latest_script(self) -> ScriptDocument | None:
        """Return the most recently created script document, if any."""
        session = self._new_session()
        try:
            row = (
                session.query(ScriptDocumentModel)
                .order_by(ScriptDocumentModel.created_at.desc())
                .first()
            )
            return _from_script_model(row) if row else None
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()

    def list_scripts(self, limit: int = 100) -> list[ScriptDocument]:
        """Return recent script documents."""
        session = self._new_session()
        try:
            rows = (
                session.query(ScriptDocumentModel)
                .order_by(ScriptDocumentModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [_from_script_model(r) for r in rows]
        finally:
            if not isinstance(self._session_factory, Session):
                session.close()
