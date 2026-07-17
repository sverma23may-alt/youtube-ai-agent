"""Unit tests for the Script Agent (no live AI provider calls).

A fake provider returns fixed text so the agent's pipeline, parsing, and
fallback logic are exercised deterministically.
"""

from __future__ import annotations

from typing import Any

from app.agents.script_agent import ScriptAgent
from app.models.script_document import ScriptDocument, VoiceStyle
from app.providers.script_provider import ProviderUnavailable, ScriptProvider
from app.schemas import ContentPlan, VideoType


class FakeScriptProvider(ScriptProvider):
    """Provider test double returning staged, deterministic text."""

    name = "fake"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        super().__init__(config)
        self.calls: list[str] = []

    def complete(self, prompt: str) -> str:
        self.calls.append(prompt)
        if "hook" in prompt.lower():
            return "You won't believe this AI trick!"
        if "structure" in prompt.lower() or "intro" in prompt.lower():
            return '{"intro": "Quick intro here.", "body": "The main content goes here."}'
        if "call-to-action" in prompt.lower() or "cta" in prompt.lower():
            return "Smash like and subscribe now!"
        if "scenes" in prompt.lower():
            return '{"scenes": [{"voiceover": "Scene one VO", "visual_prompt": "City skyline"}]}'
        if "caption" in prompt.lower():
            return "Short caption"
        if "keywords" in prompt.lower():
            return '["AI", "automation", "YouTube", "tools"]'
        if "hashtag" in prompt.lower():
            return '["#AI", "#YouTube", "#Shorts"]'
        return "fallback text"


def _plan() -> ContentPlan:
    return ContentPlan(
        topic="Top 5 AI Coding Tools",
        priority=88,
        reason="Strong trend.",
        video_type=VideoType.SHORT,
        estimated_duration=60,
        audience="Developers",
        recommended_upload_time="18:00",
    )


def test_agent_runs_full_pipeline() -> None:
    provider = FakeScriptProvider()
    agent = ScriptAgent(provider, config={})
    doc = agent.generate(_plan())

    assert isinstance(doc, ScriptDocument)
    assert doc.title == "Top 5 AI Coding Tools"
    assert doc.hook == "You won't believe this AI trick!"
    assert "Quick intro" in doc.intro
    assert "main content" in doc.body
    assert doc.cta == "Smash like and subscribe now!"
    assert len(doc.scenes) >= 3  # short video -> 3-6 scenes
    assert doc.scenes[0].voiceover.startswith("You won't believe this AI trick!")  # hook leads
    assert doc.scenes[0].caption == "Short caption"
    assert "AI" in doc.keywords
    assert "#AI" in doc.hashtags
    assert doc.voice_style is VoiceStyle.ENERGETIC
    assert doc.provider == "fake"


def test_agent_falls_back_when_provider_unavailable() -> None:
    class BrokenProvider(ScriptProvider):
        name = "broken"

        def complete(self, prompt: str) -> str:
            raise ProviderUnavailable("broken", "offline")

    agent = ScriptAgent(BrokenProvider(), config={})
    doc = agent.generate(_plan())
    # Fallbacks must still produce a coherent, non-empty document.
    assert doc.title == "Top 5 AI Coding Tools"
    assert doc.hook
    assert doc.cta
    assert doc.scenes
    assert doc.provider == "broken"


def test_agent_parses_partial_scene_response() -> None:
    class PartialProvider(ScriptProvider):
        name = "partial"

        def complete(self, prompt: str) -> str:
            if "scenes" in prompt.lower():
                return '{"scenes": [{"voiceover": "Only one scene", "visual_prompt": "X"}]}'
            return "ok"

    agent = ScriptAgent(PartialProvider(), config={})
    doc = agent.generate(_plan())
    # Scene count is driven by plan duration, not the model response length.
    assert len(doc.scenes) == agent._scene_count_for(_plan())
    assert "Only one scene" in doc.scenes[0].voiceover


def test_agent_long_video_uses_authoritative_voice() -> None:
    provider = FakeScriptProvider()
    long_plan = _plan()
    long_plan.video_type = VideoType.LONG
    agent = ScriptAgent(provider, config={})
    doc = agent.generate(long_plan)
    assert doc.voice_style is VoiceStyle.AUTHORITATIVE
