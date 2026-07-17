"""Unit tests for the Asset, Voice, and Subtitle agents (mock providers)."""

from __future__ import annotations

from app.agents.asset_agent import AssetAgent, MockAssetProvider
from app.agents.voice_agent import VoiceAgent, MockVoiceProvider
from app.agents.subtitle_agent import SubtitleAgent, MockSubtitleProvider
from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.models.production_artifacts import AssetKind


def _script() -> ScriptDocument:
    return ScriptDocument(
        title="Top 5 AI Tools",
        hook="Hook line",
        voice_style=VoiceStyle.ENERGETIC,
        estimated_duration=60,
        scenes=[
            ScriptScene(scene=1, duration=10, voiceover="First line", visual_prompt="city", caption="C1"),
            ScriptScene(scene=2, duration=20, voiceover="Second line", visual_prompt="code", caption="C2"),
        ],
        keywords=["ai"],
        hashtags=["#AI"],
    )


def test_asset_agent_one_per_scene() -> None:
    assets = AssetAgent(provider=MockAssetProvider({})).generate(_script())
    assert len(assets) == 2
    assert assets[0].scene == 1 and assets[1].scene == 2
    assert assets[0].kind is AssetKind.STOCK
    assert assets[0].uri.endswith("scene_1.mp4")


def test_voice_agent_synthesizes_per_scene() -> None:
    voices = VoiceAgent(provider=MockVoiceProvider({})).generate(_script())
    assert len(voices) == 2
    assert voices[0].scene == 1
    assert voices[0].text == "First line"
    assert voices[0].duration_seconds > 0


def test_subtitle_agent_produces_srt_vtt_captions() -> None:
    script = _script()
    voices = VoiceAgent(provider=MockVoiceProvider({})).generate(script)
    subs = SubtitleAgent(provider=MockSubtitleProvider({})).generate(script, voices)
    assert "1" in subs.srt and "-->" in subs.srt
    assert subs.srt.strip().startswith("1")
    assert subs.vtt.startswith("WEBVTT")
    assert len(subs.captions) == 2
    assert subs.captions[0]["caption"] == "C1"
