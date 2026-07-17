"""YouTube upload provider implementation.

Uses the YouTube Data API v3 with OAuth2 for authentication. Handles:
- OAuth2 token refresh (automatic)
- Resumable video upload
- Thumbnail upload
- Metadata setting (title, description, tags, privacy, category, playlist)
- Resumable upload with progress callbacks
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import httpx

from ..models.upload_job import UploadJob, UploadMetadata, UploadResult
from .upload_provider import ProviderUnavailable, UploadProvider, register_provider


# YouTube API scopes required for upload
YOUTUBE_UPLOAD_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtubepartner",
]


@register_provider
class YouTubeProvider(UploadProvider):
    """Upload videos to YouTube using the Data API v3."""

    name = "youtube"

    # YouTube API endpoints
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
    THUMBNAIL_URL = "https://www.googleapis.com/youtube/v3/thumbnails/set"
    PLAYLIST_URL = "https://www.googleapis.com/youtube/v3/playlistItems"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        super().__init__(config)
        self._client_id = self._config.get("youtube.client_id")
        self._client_secret = self._config.get("youtube.client_secret")
        self._token_file = Path(self._config.get("youtube.token_file", "backend/data/youtube_token.json"))
        self._refresh_token = self._config.get("youtube.refresh_token")
        self._access_token: str | None = None
        self._token_expiry: float = 0

        # Ensure token file directory exists
        self._token_file.parent.mkdir(parents=True, exist_ok=True)

        # Load existing token if available
        self._load_token()

    # --- public API ---------------------------------------------------------

    def upload(self, job: UploadJob, video_path: str, metadata: UploadMetadata) -> UploadResult:
        """Upload a video to YouTube with the given metadata."""
        if not os.path.exists(video_path):
            raise ProviderUnavailable(self.name, f"Video file not found: {video_path}")

        # Ensure we have a valid access token
        self._ensure_valid_token()

        # Step 1: Initiate resumable upload
        self._progress_callback(job, 5.0, metadata.stage if hasattr(metadata, 'stage') else None)
        upload_id = self._initiate_resumable_upload(job, metadata)

        # Step 2: Upload video bytes (resumable)
        self._progress_callback(job, 10.0)
        video_id = self._upload_video_bytes(job, video_path, upload_id)

        # Step 3: Upload thumbnail if available
        self._progress_callback(job, 85.0)
        # Thumbnail would be uploaded here if we have a thumbnail path
        # For now, skip - can be added later

        # Step 4: Add to playlist if specified
        if metadata.playlist_id:
            self._add_to_playlist(video_id, metadata.playlist_id)

        # Return result
        return UploadResult(
            platform="youtube",
            video_id=video_id,
            url=f"https://youtu.be/{video_id}",
            raw_response={"video_id": video_id},
        )

    # --- OAuth2 token management --------------------------------------------

    def _load_token(self) -> None:
        """Load OAuth tokens from file."""
        if self._token_file.exists():
            try:
                data = json.loads(self._token_file.read_text())
                self._access_token = data.get("access_token")
                self._refresh_token = data.get("refresh_token", self._refresh_token)
                self._token_expiry = data.get("expiry", 0)
            except (json.JSONDecodeError, OSError):
                pass

    def _save_token(self) -> None:
        """Save OAuth tokens to file."""
        data = {
            "access_token": self._access_token,
            "refresh_token": self._refresh_token,
            "expiry": self._token_expiry,
        }
        self._token_file.write_text(json.dumps(data))

    def _ensure_valid_token(self) -> None:
        """Ensure we have a valid access token, refreshing if needed."""
        if self._access_token and time.time() < self._token_expiry - 60:
            return  # Token still valid

        if self._refresh_token:
            self._refresh_access_token()
        elif self._client_id and self._client_secret:
            # No refresh token - would need OAuth flow (not implemented here)
            raise ProviderUnavailable(
                self.name,
                "No refresh token available. Run OAuth flow to obtain one.",
            )
        else:
            raise ProviderUnavailable(
                self.name,
                "No OAuth credentials configured. Set youtube.client_id and youtube.client_secret.",
            )

    def _refresh_access_token(self) -> None:
        """Refresh the access token using the refresh token."""
        if not self._refresh_token:
            raise ProviderUnavailable(self.name, "No refresh token available.")

        data = {
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "refresh_token": self._refresh_token,
            "grant_type": "refresh_token",
        }

        with httpx.Client(timeout=30) as client:
            response = client.post(self.TOKEN_URL, data=data)
            if response.status_code != 200:
                raise ProviderUnavailable(
                    self.name,
                    f"Token refresh failed: {response.status_code} {response.text}",
                )

            data = response.json()
            self._access_token = data["access_token"]
            expires_in = data.get("expires_in", 3600)
            self._token_expiry = time.time() + expires_in
            self._refresh_token = data.get("refresh_token", self._refresh_token)
            self._save_token()

    def _get_headers(self) -> dict[str, str]:
        """Get authorization headers for API requests."""
        return {"Authorization": f"Bearer {self._access_token}"}

    # --- YouTube API calls --------------------------------------------------

    def _initiate_resumable_upload(self, job: UploadJob, metadata: UploadMetadata) -> str:
        """Start a resumable upload session and return the upload URL."""
        body = {
            "snippet": {
                "title": metadata.title,
                "description": metadata.description,
                "tags": metadata.tags,
                "categoryId": metadata.category_id,
            },
            "status": {
                "privacyStatus": metadata.privacy_status.value,
                "selfDeclaredMadeForKids": metadata.made_for_kids,
            },
        }

        if metadata.notify_subscribers is not None:
            body["status"]["publishAt"] = None  # Immediate publish

        headers = {
            **self._get_headers(),
            "Content-Type": "application/json",
            "X-Upload-Content-Type": "video/*",
            "X-Upload-Content-Length": str(os.path.getsize("")),  # Will be set in upload
        }

        with httpx.Client(timeout=60) as client:
            response = client.post(
                self.UPLOAD_URL,
                params={"part": "snippet,status", "uploadType": "resumable"},
                json=body,
                headers=headers,
            )

            if response.status_code not in (200, 201):
                raise ProviderUnavailable(
                    self.name,
                    f"Failed to initiate upload: {response.status_code} {response.text}",
                )

            location = response.headers.get("Location")
            if not location:
                raise ProviderUnavailable(self.name, "No upload URL returned by YouTube")
            return location

    def _upload_video_bytes(self, job: UploadJob, video_path: str, upload_url: str) -> str:
        """Upload video bytes using resumable upload."""
        file_size = os.path.getsize(video_path)
        chunk_size = 10 * 1024 * 1024  # 10 MB chunks

        with open(video_path, "rb") as f:
            start = 0
            while start < file_size:
                end = min(start + chunk_size, file_size)
                chunk = f.read(end - start)
                if not chunk:
                    break

                headers = {
                    **self._get_headers(),
                    "Content-Range": f"bytes {start}-{end - 1}/{file_size}",
                    "Content-Length": str(end - start),
                }

                with httpx.Client(timeout=120) as client:
                    response = client.put(upload_url, content=chunk, headers=headers)

                if response.status_code in (200, 201):
                    # Upload complete
                    try:
                        data = response.json()
                        return data.get("id", "")
                    except json.JSONDecodeError:
                        pass
                elif response.status_code == 308:
                    # Resume incomplete - continue
                    range_header = response.headers.get("Range")
                    if range_header:
                        # Range: bytes=0-<end>
                        end_byte = int(range_header.split("-")[1])
                        start = end_byte + 1
                    else:
                        start = end
                    # Update progress
                    progress = 10 + 75 * (start / file_size)
                    self._progress_callback(job, progress)
                    continue
                else:
                    raise ProviderUnavailable(
                        self.name,
                        f"Upload failed: {response.status_code} {response.text}",
                    )

        raise ProviderUnavailable(self.name, "Upload did not complete")

    def _upload_thumbnail(self, video_id: str, thumbnail_path: str) -> None:
        """Upload a custom thumbnail for the video."""
        if not os.path.exists(thumbnail_path):
            return

        with open(thumbnail_path, "rb") as f:
            with httpx.Client(timeout=30) as client:
                response = client.post(
                    self.THUMBNAIL_URL,
                    params={"videoId": video_id},
                    headers=self._get_headers(),
                    files={"media": (os.path.basename(thumbnail_path), f, "image/jpeg")},
                )

                if response.status_code not in (200, 201):
                    # Thumbnail upload is non-critical
                    pass

    def _add_to_playlist(self, video_id: str, playlist_id: str) -> None:
        """Add the uploaded video to a playlist."""
        body = {
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {
                    "kind": "youtube#video",
                    "videoId": video_id,
                },
            },
        }

        with httpx.Client(timeout=30) as client:
            response = client.post(
                self.PLAYLIST_URL,
                params={"part": "snippet"},
                json=body,
                headers={**self._get_headers(), "Content-Type": "application/json"},
            )

            if response.status_code not in (200, 201):
                # Playlist addition is non-critical
                pass