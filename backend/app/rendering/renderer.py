"""Video rendering abstraction.

A ``VideoRenderer`` turns a ``VideoJob`` + its source ``ScriptDocument`` into a
``VideoPackage`` of artifacts. The contract is intentionally provider-agnostic:
Sprint 4.1 ships a mock ``ShortsFactoryRenderer`` that fabricates artifact
metadata without executing any external system. Sprint 4.2 will add a real
Shorts Factory renderer implementing the same interface, selected by config,
without any change to the queue, worker, or service layers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from ..models.production_artifacts import ProductionContext
from ..models.script_document import ScriptDocument
from ..models.video_job import ArtifactRef, VideoJob, VideoPackage
from ..storage.artifact_storage import ArtifactStorage


class VideoRenderer(ABC):
    """Contract every video renderer implements.

    Renderers consume a fully assembled ``ProductionContext`` (assets, voice,
    subtitles) plus an ``ArtifactStorage`` and turn it into a ``VideoPackage``.
    They are intentionally agnostic to *how* those inputs were produced, so the
    Shorts Factory, FFmpeg, Remotion, MoviePy, or cloud renderers are
    interchangeable with no change to the agent/worker layer.
    """

    #: Unique renderer name used for configuration and audit metadata.
    name: str = "base"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    @abstractmethod
    def render(
        self,
        job: VideoJob,
        script: ScriptDocument,
        context: ProductionContext,
        storage: ArtifactStorage,
    ) -> VideoPackage:
        """Render the assembled context into a VideoPackage of stored artifacts."""


class RendererUnavailable(Exception):
    """Raised when a renderer cannot fulfil a job."""

    def __init__(self, renderer: str, reason: str) -> None:
        super().__init__(f"Renderer '{renderer}' unavailable: {reason}")
        self.renderer = renderer
        self.reason = reason


_REGISTRY: dict[str, type[VideoRenderer]] = {}


def register_renderer(cls: type[VideoRenderer]) -> type[VideoRenderer]:
    """Decorator registering a renderer class by its ``name``."""
    _REGISTRY[cls.name] = cls
    return cls


def get_renderer(name: str | None = None, config: dict[str, Any] | None = None) -> VideoRenderer:
    """Return the configured renderer (defaults to the mock Shorts Factory)."""
    # Ensure the built-in mock renderer is registered before lookup.
    from .shorts_factory import ShortsFactoryRenderer  # noqa: F401  (registers on import)

    config = config or {}
    name = name or str(config.get("production.renderer", "shorts_factory_mock"))
    cls = _REGISTRY.get(name)
    if cls is None:
        cls = _REGISTRY.get("shorts_factory_mock")
    if cls is None:
        raise RendererUnavailable(name, "no renderer implementation registered")
    return cls(config)
