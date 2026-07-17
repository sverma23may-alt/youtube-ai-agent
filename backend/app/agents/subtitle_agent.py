"""Subtitle Agent.

Responsibility: build SRT + WebVTT subtitle files and per-scene caption
metadata from the script scenes and their synthesized voice durations. This is
pure, deterministic logic; a ``SubtitleProvider`` hook is provided so future
formatting/translation providers can be slotted in without changing the agent
or the worker.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models.production_artifacts import SubtitleResult, VoiceResult
from ..models.script_document import ScriptDocument


class SubtitleProvider(ABC):
    """Optional hook for subtitle formatting/translation."""

    name: str = "base"

    @abstractmethod
    def format(self, cues: list[dict[str, Any]]) -> SubtitleResult:
        """Return SRT/VTT/captions from a list of cue dicts."""


def _to_seconds(mmss: float) -> float:
    return float(mmss)


class SubtitleAgent:
    """Generate subtitle artifacts for a script."""

    def __init__(self, provider: SubtitleProvider | None = None, config: dict[str, Any] | None = None) -> None:
        self._provider = provider or MockSubtitleProvider(config or {})
        self._config = config or {}

    def generate(self, script: ScriptDocument, voices: list[VoiceResult]) -> SubtitleResult:
        """Build subtitle cues from scene voiceovers and voice durations."""
        by_scene: dict[int, VoiceResult] = {v.scene: v for v in voices}
        cues: list[dict[str, Any]] = []
        cursor = 0.0
        for scene in script.scenes:
            text = scene.voiceover or script.hook
            duration = by_scene.get(scene.scene)
            dur = duration.duration_seconds if duration else float(scene.duration)
            start = cursor
            end = cursor + dur
            cues.append({
                "index": scene.scene,
                "start": round(start, 3),
                "end": round(end, 3),
                "text": text,
                "caption": scene.caption,
            })
            cursor = end
        return self._provider.format(cues)


class MockSubtitleProvider(SubtitleProvider):
    """Deterministic subtitle formatter producing SRT + VTT + caption metadata."""

    name = "mock"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    def format(self, cues: list[dict[str, Any]]) -> SubtitleResult:
        srt_lines: list[str] = []
        vtt_lines: list[str] = ["WEBVTT", ""]
        captions: list[dict[str, Any]] = []
        for cue in cues:
            idx = cue["index"]
            start = _fmt(cue["start"])
            end = _fmt(cue["end"])
            text = cue["text"]
            srt_lines.append(str(idx))
            srt_lines.append(f"{start} --> {end}")
            srt_lines.append(text)
            srt_lines.append("")
            vtt_lines.append(f"{start}.000 --> {end}.000")
            vtt_lines.append(text)
            vtt_lines.append("")
            captions.append({"scene": idx, "text": text, "caption": cue.get("caption", "")})
        return SubtitleResult(
            srt="\n".join(srt_lines).strip() + "\n",
            vtt="\n".join(vtt_lines).strip() + "\n",
            captions=captions,
        )


def _fmt(seconds: float) -> str:
    total = int(round(seconds * 1000))
    ms = total % 1000
    total //= 1000
    s = total % 60
    total //= 60
    m = total % 60
    h = total // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
