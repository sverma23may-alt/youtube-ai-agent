"""Unit tests for artifact storage backends."""

from __future__ import annotations

from app.storage.artifact_storage import LocalArtifactStorage, MemoryArtifactStorage, get_storage


def test_memory_storage_roundtrip() -> None:
    store = MemoryArtifactStorage()
    ref = store.save("job/x.mp4", b"DATA", "video/mp4")
    assert store.exists("job/x.mp4")
    assert ref.kind == "video"
    assert ref.content_type == "video/mp4"
    assert ref.url.startswith("/mem/")


def test_local_storage_writes_file(tmp_path) -> None:
    store = LocalArtifactStorage(root=str(tmp_path / "artifacts"))
    ref = store.save("job/x.mp4", b"DATA", "video/mp4")
    from pathlib import Path

    assert Path(ref.path).exists()
    assert Path(ref.path).read_bytes() == b"DATA"
    assert ref.kind == "video"


def test_storage_factory_selects_backend() -> None:
    assert isinstance(get_storage({"production.storage_backend": "memory"}), MemoryArtifactStorage)
    assert isinstance(get_storage({"production.storage_backend": "local"}), LocalArtifactStorage)
