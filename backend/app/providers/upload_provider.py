"""YouTube upload provider abstraction.

An ``UploadProvider`` is the swappable backend that performs the actual upload to a
platform (YouTube, Instagram, TikTok, etc.). The ``YouTubeProvider`` uses the
YouTube Data API v3 with OAuth2 for authentication.

Adding a new platform only requires implementing ``UploadProvider`` and registering
it via ``register_provider``; no changes to the worker, service, or API layers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models.upload_job import UploadJob, UploadMetadata, UploadResult, UploadStatus


class UploadProvider(ABC):
    """Contract every upload provider implements."""

    #: Unique provider name, used for configuration and audit.
    name: str = "base"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    @property
    def enabled(self) -> bool:
        """Return True when this provider is selected in configuration."""
        selected = self._config.get("upload.provider")
        if not selected:
            return self.name == "youtube"
        return selected == self.name

    @abstractmethod
    def upload(self, job: UploadJob, video_path: str, metadata: UploadMetadata) -> UploadResult:
        """Upload the video file with metadata and return the result.

        Args:
            job: The upload job containing package_id and tracking info.
            video_path: Local filesystem path to the video file (MP4).
            metadata: Title, description, tags, privacy, etc.

        Returns:
            UploadResult with video_id, URL, and raw response.

        Raises:
            ProviderUnavailable: If auth fails, quota exceeded, or network error.
        """

    def _progress_callback(self, job: UploadJob, progress: float, stage: UploadStatus | None = None) -> None:
        """Optional hook for providers that support progress reporting."""
        if stage:
            job.status = stage
        job.progress = progress


class ProviderUnavailable(Exception):
    """Raised when an upload provider cannot fulfil a request."""

    def __init__(self, provider: str, reason: str) -> None:
        super().__init__(f"Upload provider '{provider}' unavailable: {reason}")
        self.provider = provider
        self.reason = reason


_PROVIDER_REGISTRY: dict[str, type[UploadProvider]] = {}


def register_provider(cls: type[UploadProvider]) -> type[UploadProvider]:
    """Decorator registering a provider class by its ``name``."""
    _PROVIDER_REGISTRY[cls.name] = cls
    return cls


def get_upload_provider(config: dict[str, Any] | None = None) -> UploadProvider:
    """Return the configured upload provider (defaults to YouTube)."""
    config = config or {}
    name = str(config.get("upload.provider", "youtube") or "youtube")
    provider_cls = _PROVIDER_REGISTRY.get(name)
    if provider_cls is None:
        provider_cls = _PROVIDER_REGISTRY.get("youtube")
    if provider_cls is None:
        raise ProviderUnavailable(name, "no provider implementation registered")
    return provider_cls(config)