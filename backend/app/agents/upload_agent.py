"""Upload Agent.

The UploadAgent orchestrates the upload pipeline for a single job. It takes
an UploadProvider (which handles the actual platform-specific upload) and
a VideoPackage, and coordinates the upload of video, thumbnail, and metadata.
"""

from __future__ import annotations

from typing import Any

from ..models.upload_job import UploadJob, UploadMetadata, UploadResult
from ..providers.upload_provider import ProviderUnavailable, UploadProvider, get_upload_provider
from ..storage.artifact_storage import ArtifactStorage, get_storage


class UploadAgent:
    """Upload a video to a platform using the configured provider."""

    def __init__(
        self,
        provider: UploadProvider | None = None,
        storage: ArtifactStorage | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._provider = provider or get_upload_provider(config)
        self._storage = storage or get_storage(config)
        self._config = config or {}

    def upload(self, job: UploadJob, video_path: str, metadata: UploadMetadata) -> UploadResult:
        """Upload a video file with the given metadata."""
        return self._provider.upload(job, video_path, metadata)