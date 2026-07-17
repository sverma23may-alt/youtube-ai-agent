"""Artifact storage abstraction.

A ``ArtifactStorage`` persists produced bytes (video, audio, images, subtitles,
metadata) at a configurable location and returns an ``ArtifactRef``. The
default ``LocalArtifactStorage`` writes to the local filesystem under
``production.storage_path``; a ``MemoryArtifactStorage`` keeps bytes in memory
(used by tests). Cloud renderers/storage backends (S3, GCS) implement the same
interface, so the worker and renderer are storage-agnostic.
"""

from __future__ import annotations

import io
from abc import ABC, abstractmethod
from typing import Any

from ..models.video_job import ArtifactRef


class ArtifactStorage(ABC):
    """Contract for storing production artifacts."""

    @abstractmethod
    def save(self, key: str, data: bytes, content_type: str) -> ArtifactRef:
        """Persist ``data`` under ``key`` and return a reference."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Return True if an artifact exists for ``key``."""

    @abstractmethod
    def url_for(self, key: str) -> str:
        """Return a retrievable URL/path for ``key``."""


class LocalArtifactStorage(ArtifactStorage):
    """Filesystem-backed storage under a configurable root directory."""

    def __init__(self, root: str = "artifacts") -> None:
        self._root = root

    def save(self, key: str, data: bytes, content_type: str) -> ArtifactRef:
        from pathlib import Path

        path = Path(self._root) / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return ArtifactRef(kind=_kind_from_key(key), path=str(path), url=f"/{key}", content_type=content_type)

    def exists(self, key: str) -> bool:
        from pathlib import Path

        return (Path(self._root) / key).exists()

    def url_for(self, key: str) -> str:
        return f"/{key}"


class MemoryArtifactStorage(ArtifactStorage):
    """In-memory storage for tests; no real filesystem writes."""

    def __init__(self, base_url: str = "/mem") -> None:
        self._store: dict[str, bytes] = {}
        self._base_url = base_url

    def save(self, key: str, data: bytes, content_type: str) -> ArtifactRef:
        self._store[key] = data
        return ArtifactRef(
            kind=_kind_from_key(key),
            path=key,
            url=f"{self._base_url}/{key}",
            content_type=content_type,
        )

    def exists(self, key: str) -> bool:
        return key in self._store

    def url_for(self, key: str) -> str:
        return f"{self._base_url}/{key}"


def _kind_from_key(key: str) -> str:
    lower = key.lower()
    if lower.endswith(".mp4") or lower.endswith(".mov") or lower.endswith(".webm"):
        return "video"
    if lower.endswith((".jpg", ".jpeg", ".png", ".webp")):
        return "thumbnail"
    if lower.endswith((".srt", ".vtt")):
        return "subtitle"
    if lower.endswith((".mp3", ".wav", ".m4a", ".ogg")):
        return "audio"
    if lower.endswith(".json"):
        return "metadata"
    return "file"


def get_storage(config: dict[str, Any] | None = None) -> ArtifactStorage:
    """Return the configured storage backend (local by default)."""
    config = config or {}
    backend = str(config.get("production.storage_backend", "local"))
    if backend == "memory":
        return MemoryArtifactStorage()
    return LocalArtifactStorage(str(config.get("production.storage_path", "artifacts")))
