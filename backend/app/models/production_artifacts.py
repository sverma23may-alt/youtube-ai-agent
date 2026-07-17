"""Intermediate production artifacts passed between agents and the renderer.

A ``ProductionContext`` is assembled by the worker from the Asset/Voice/Subtitle
agents and handed to any ``VideoRenderer``. Renderers are intentionally
agnostic to *how* assets/audio/subtitles were produced; they only consume this
context. This keeps the pipeline swappable across Shorts Factory, FFmpeg,
Remotion, MoviePy, or cloud renderers without changing the agent layer.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AssetKind(str, Enum):
    """Type of visual asset produced for a scene."""

    STOCK = "stock"
    GENERATED_IMAGE = "generated_image"
    GENERATED_ANIMATION = "generated_animation"


class Asset(BaseModel):
    """A visual asset for one scene."""

    scene: int = Field(ge=1, description="1-based scene index.")
    kind: AssetKind = AssetKind.STOCK
    prompt: str = Field(default="", description="Source prompt / query.")
    uri: str = Field(default="", description="URI, URL, or storage key for the asset.")
    content_type: str = Field(default="video/mp4")


class VoiceResult(BaseModel):
    """Synthesized narration for one scene."""

    scene: int = Field(ge=1, description="1-based scene index.")
    text: str = Field(default="")
    uri: str = Field(default="", description="URI/URL/storage key of the audio file.")
    duration_seconds: float = Field(default=0.0, ge=0.0)
    voice: str = Field(default="default")


class SubtitleResult(BaseModel):
    """Caption/subtitle data for the whole video."""

    srt: str = Field(default="", description="SRT-formatted subtitles.")
    vtt: str = Field(default="", description="WebVTT-formatted subtitles.")
    captions: list[dict[str, Any]] = Field(default_factory=list, description="Per-scene caption metadata.")


class ProductionContext(BaseModel):
    """Assembled inputs consumed by a renderer to produce a VideoPackage."""

    assets: list[Asset] = Field(default_factory=list)
    voices: list[VoiceResult] = Field(default_factory=list)
    subtitles: SubtitleResult | None = None

    def voice_for(self, scene: int) -> VoiceResult | None:
        for v in self.voices:
            if v.scene == scene:
                return v
        return None

    def asset_for(self, scene: int) -> Asset | None:
        for a in self.assets:
            if a.scene == scene:
                return a
        return None
