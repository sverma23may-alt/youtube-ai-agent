"""Unit tests for the Script Repository (in-memory SQLite, no mocks)."""

from __future__ import annotations

from app.repositories.script_repository import ScriptRepository
from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle


def test_save_and_get_script(script_repository: ScriptRepository, sample_script: ScriptDocument) -> None:
    stored = script_repository.save_script(sample_script)
    assert stored.id == sample_script.id

    fetched = script_repository.get_script(stored.id)
    assert fetched is not None
    assert fetched.title == sample_script.title
    assert fetched.hook == sample_script.hook
    assert fetched.voice_style is VoiceStyle.ENERGETIC
    assert len(fetched.scenes) == 2
    assert fetched.scenes[0].caption == sample_script.scenes[0].caption
    assert fetched.keywords == sample_script.keywords
    assert fetched.hashtags == sample_script.hashtags


def test_get_missing_script_returns_none(script_repository: ScriptRepository) -> None:
    assert script_repository.get_script("does-not-exist") is None


def test_latest_script_returns_most_recent(
    script_repository: ScriptRepository,
    sample_script: ScriptDocument,
) -> None:
    script_repository.save_script(sample_script)

    newer = sample_script.model_copy(deep=True)
    newer.id = "another-id"
    newer.title = "Newer script"
    script_repository.save_script(newer)

    latest = script_repository.get_latest_script()
    assert latest is not None
    assert latest.title == "Newer script"


def test_list_scripts_returns_all(script_repository: ScriptRepository, sample_script: ScriptDocument) -> None:
    script_repository.save_script(sample_script)
    another = sample_script.model_copy(deep=True)
    another.id = "second-id"
    script_repository.save_script(another)
    assert len(script_repository.list_scripts()) == 2


def test_scenes_roundtrip_with_empty_list(script_repository: ScriptRepository) -> None:
    doc = ScriptDocument(
        title="No scenes",
        scenes=[],
        voice_style=VoiceStyle.CALM,
        keywords=[],
        hashtags=[],
    )
    stored = script_repository.save_script(doc)
    fetched = script_repository.get_script(stored.id)
    assert fetched is not None
    assert fetched.scenes == []
    assert fetched.keywords == []
