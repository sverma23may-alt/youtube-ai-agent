"""Voice Agent.

Responsibility: synthesize narration audio for each scene's voiceover. The
agent delegates synthesis to a swappable ``VoiceProvider``. Future providers —
OpenAI TTS, Google TTS, ElevenLabs, Azure Speech, local Piper — are added by
subclassing ``VoiceProvider`` without changing this agent or the worker.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models.production_artifacts import VoiceResult
from ..models.script_document import ScriptDocument


class VoiceProvider(ABC):
    """Contract every narration/voice provider implements."""

    name: str = "base"

    @abstractmethod
    def synthesize(self, scene: int, text: str, voice: str) -> VoiceResult:
        """Return synthesized audio metadata for the given scene text."""


class VoiceAgent:
    """Synthesize narration for every scene of a script."""

    def __init__(self, provider: VoiceProvider | None = None, config: dict[str, Any] | None = None) -> None:
        self._provider = provider or MockVoiceProvider(config or {})
        self._config = config or {}

    def generate(self, script: ScriptDocument) -> list[VoiceResult]:
        """Produce one voice result per scene."""
        voice = str(self._config.get("production.voice", "default"))
        results: list[VoiceResult] = []
        for scene in script.scenes:
            text = scene.voiceover or script.hook
            results.append(self._provider.synthesize(scene.scene, text, voice))
        return results


class MockVoiceProvider(VoiceProvider):
    """Deterministic, network-free voice provider for development and tests.

    Estimates duration from word count and emits a reference URI. Real TTS
    providers (OpenAI, Google, ElevenLabs, Azure, Piper) override ``synthesize``.
    """

    name = "mock"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    def synthesize(self, scene: int, text: str, voice: str) -> VoiceResult:
        words = max(1, len((text or "").split()))
        # ~2.5 words per second for energetic short-form narration.
        duration = round(words / 2.5, 2)
        safe_voice = voice or "default"
        return VoiceResult(
            scene=scene,
            text=text,
            uri=f"audio/scene_{scene}.mp3",
            duration_seconds=duration,
            voice=safe_voice,
        )
