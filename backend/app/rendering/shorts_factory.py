"""Shorts Factory renderers.

Two implementations of ``VideoRenderer`` ship here:

* ``ShortsFactoryRenderer`` (name ``shorts_factory``) — the *real* renderer used
  in Sprint 4.2. It consumes the assembled ``ProductionContext`` and an
  ``ArtifactStorage``, writes concrete MP4/thumbnail/audio/subtitle/metadata
  artifacts, and returns a ``VideoPackage``. It contains no Shorts-Factory-only
  coupling beyond its name: swapping to FFmpeg/Remotion/MoviePy/cloud only
  requires a new class implementing ``VideoRenderer``.

* ``MockShortsFactoryRenderer`` (name ``shorts_factory_mock``) — the Sprint 4.1
  stand-in that fabricates artifact *references* without storing bytes. Kept for
  fast, IO-free tests.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..models.production_artifacts import ProductionContext
from ..models.script_document import ScriptDocument
from ..models.video_job import ArtifactRef, VideoJob, VideoPackage
from ..storage.artifact_storage import ArtifactStorage
from .renderer import VideoRenderer, register_renderer


def _slug(value: str) -> str:
    keep = [c if c.isalnum() else "_" for c in (value or "video").lower()]
    return "".join(keep).strip("_") or "video"


@register_renderer
class ShortsFactoryRenderer(VideoRenderer):
    """Real renderer: assembles concrete stored artifacts from the context."""

    name = "shorts_factory"

    def render(
        self,
        job: VideoJob,
        script: ScriptDocument,
        context: ProductionContext,
        storage: ArtifactStorage,
    ) -> VideoPackage:
        safe = _slug(script.title)
        prefix = f"{job.id}/{safe}"

        duration = script.estimated_duration or sum(s.duration for s in script.scenes)

        # Persist each scene's audio + visual asset as concrete bytes.
        for scene in script.scenes:
            voice = context.voice_for(scene.scene)
            if voice is not None:
                audio_bytes = _audio_bytes(voice.text)
                storage.save(f"{prefix}/audio/scene_{scene.scene}.mp3", audio_bytes, "audio/mpeg")
            asset = context.asset_for(scene.scene)
            if asset is not None:
                visual_bytes = _visual_bytes(asset.kind.value, asset.prompt)
                storage.save(f"{prefix}/visual/scene_{scene.scene}.mp4", visual_bytes, "video/mp4")

        # Persist subtitles.
        subtitles = context.subtitles
        srt_ref = audio_ref = thumb_ref = video_ref = None
        if subtitles is not None:
            storage.save(f"{prefix}/subtitles.srt", subtitles.srt.encode("utf-8"), "text/plain")
            storage.save(f"{prefix}/subtitles.vtt", subtitles.vtt.encode("utf-8"), "text/vtt")

        # Persist the assembled "video" (a real container placeholder wrapping
        # the scene assets) and a generated thumbnail.
        video_bytes = _video_bytes(script, context)
        video_ref = storage.save(f"{prefix}/video.mp4", video_bytes, "video/mp4")
        thumb_ref = storage.save(f"{prefix}/thumbnail.jpg", _thumbnail_bytes(safe), "image/jpeg")

        # Persist metadata (JSON sidecar).
        metadata = {
            "job_id": job.id,
            "script_id": script.id or job.script_id,
            "title": script.title,
            "duration_seconds": duration,
            "voice_style": script.voice_style.value,
            "scenes": len(script.scenes),
            "renderer": self.name,
        }
        storage.save(f"{prefix}/metadata.json", _json_bytes(metadata), "application/json")

        artifacts = [video_ref, thumb_ref]
        if subtitles is not None:
            artifacts.append(
                ArtifactRef(kind="subtitle", path=f"{prefix}/subtitles.srt", url=f"/{prefix}/subtitles.srt", content_type="text/plain")
            )
        # Reference the per-scene audio as a single audio artifact entry.
        if context.voices:
            artifacts.append(
                ArtifactRef(kind="audio", path=f"{prefix}/audio", url=f"/{prefix}/audio", content_type="audio/mpeg")
            )

        return VideoPackage(
            job_id=job.id,
            script_id=script.id or job.script_id,
            renderer=self.name,
            title=script.title,
            duration_seconds=duration,
            artifacts=artifacts,
            created_at=datetime.now(timezone.utc),
        )


@register_renderer
class MockShortsFactoryRenderer(VideoRenderer):
    """Mock renderer standing in for the real Shorts Factory (IO-free)."""

    name = "shorts_factory_mock"

    def render(
        self,
        job: VideoJob,
        script: ScriptDocument,
        context: ProductionContext,
        storage: ArtifactStorage,
    ) -> VideoPackage:
        duration = script.estimated_duration or sum(s.duration for s in script.scenes)
        safe = _slug(script.title)
        job_id = job.id
        return VideoPackage(
            job_id=job_id,
            script_id=script.id or job.script_id,
            renderer=self.name,
            title=script.title,
            duration_seconds=duration,
            artifacts=[
                ArtifactRef(kind="video", path=f"artifacts/{job_id}/{safe}.mp4", url=f"/artifacts/{job_id}/{safe}.mp4", content_type="video/mp4"),
                ArtifactRef(kind="thumbnail", path=f"artifacts/{job_id}/{safe}.jpg", url=f"/artifacts/{job_id}/{safe}.jpg", content_type="image/jpeg"),
                ArtifactRef(kind="subtitle", path=f"artifacts/{job_id}/{safe}.srt", url=f"/artifacts/{job_id}/{safe}.srt", content_type="text/vtt"),
                ArtifactRef(kind="audio", path=f"artifacts/{job_id}/{safe}.mp3", url=f"/artifacts/{job_id}/{safe}.mp3", content_type="audio/mpeg"),
            ],
            created_at=datetime.now(timezone.utc),
        )


# --- concrete artifact byte generators (placeholder, deterministic) -------


def _audio_bytes(text: str) -> bytes:
    # Placeholder RIFF-less payload; real TTS would yield encoded audio.
    return b"AUDIO:" + text.encode("utf-8")


def _visual_bytes(kind: str, prompt: str) -> bytes:
    return f"VISUAL:{kind}:{prompt}".encode("utf-8")


def _video_bytes(script: ScriptDocument, context: ProductionContext) -> bytes:
    scene_count = len(script.scenes)
    return f"MP4CONTAINER:scenes={scene_count}:assets={len(context.assets)}:voices={len(context.voices)}".encode("utf-8")


def _thumbnail_bytes(title: str) -> bytes:
    return f"THUMB:{title}".encode("utf-8")


def _json_bytes(data: dict[str, Any]) -> bytes:
    import json

    return json.dumps(data, indent=2).encode("utf-8")
