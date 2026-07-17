"""Domain model for generated video scripts.

A ``ScriptDocument`` is the single, stable contract produced by the Script
Agent and consumed by the API, repository, and (eventually) the Sprint 4 Video
Agent. It is framework-agnostic (Pydantic) so the React frontend and FastAPI
layer agree on the same shape.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class VoiceStyle(str, Enum):
    """Tone used for the voiceover narration."""

    ENERGETIC = "Energetic"
    CALM = "Calm"
    AUTHORITATIVE = "Authoritative"
    FRIENDLY = "Friendly"
    FUNNY = "Funny"
    DRAMATIC = "Dramatic"


class ScriptScene(BaseModel):
    """A single timed scene within a script."""

    scene: int = Field(ge=1, description="1-based scene index.")
    duration: int = Field(ge=0, description="Scene length in seconds.")
    voiceover: str = Field(default="", description="Narration spoken in this scene.")
    visual_prompt: str = Field(default="", description="Guidance for the visual/footage.")
    caption: str = Field(default="", description="On-screen caption / subtitle.")


class ScriptDocument(BaseModel):
    """Complete production-ready script generated from a ContentPlan."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    plan_id: str | None = Field(default=None, description="Source ContentPlan id, if known.")
    title: str
    hook: str = Field(default="", description="Attention-grabbing opening line.")
    intro: str = Field(default="", description="Brief setup after the hook.")
    body: str = Field(default="", description="Main script content / scene narration.")
    cta: str = Field(default="", description="Call to action closing.")
    voice_style: VoiceStyle = VoiceStyle.ENERGETIC
    estimated_duration: int = Field(default=0, ge=0, description="Total estimated length in seconds.")
    scenes: list[ScriptScene] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    provider: str | None = Field(default=None, description="ScriptProvider used (for audit).")
    model: str | None = Field(default=None, description="Model used (for audit).")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def model_dump_jsonable(self) -> dict[str, Any]:
        """Return a JSON-serializable representation for persistence/API."""
        return self.model_dump(mode="json")
