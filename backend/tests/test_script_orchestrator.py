"""Orchestrator tests including the new Script stage (no live providers)."""

from __future__ import annotations

from typing import Any

from app.models.script_document import ScriptDocument, ScriptScene, VoiceStyle
from app.orchestrator import ContentOrchestrator
from app.repositories.script_repository import ScriptRepository
from app.schemas import CompetitionLevel, ContentPlan, ResearchResult, VideoType


class StubResearch:
    def __init__(self, results: list[ResearchResult]) -> None:
        self._results = results

    async def run(self) -> list[ResearchResult]:
        return list(self._results)


class StubPlanning:
    def plan(self, results: list[ResearchResult]) -> ContentPlan:
        return ContentPlan(
            topic="AI automation for YouTube creators",
            priority=88,
            reason="Strong trend.",
            video_type=VideoType.SHORT,
            estimated_duration=60,
            audience="Tech creators",
            recommended_upload_time="18:00",
        )


class StubScript:
    def __init__(self) -> None:
        self.called_with: ContentPlan | None = None

    def generate(self, plan: ContentPlan) -> ScriptDocument:
        self.called_with = plan
        return ScriptDocument(
            plan_id=plan.id,
            title=plan.topic,
            hook="Hook",
            voice_style=VoiceStyle.ENERGETIC,
            estimated_duration=60,
            scenes=[ScriptScene(scene=1, duration=10, voiceover="v", visual_prompt="p", caption="c")],
            keywords=["ai"],
            hashtags=["#AI"],
            provider="stub",
            model="stub-1",
        )


def _result(title: str, trend: int) -> ResearchResult:
    return ResearchResult(
        title=title,
        source="stub",
        category="tech",
        trend_score=trend,
        competition=CompetitionLevel.LOW,
    )


async def test_orchestrator_runs_script_stage_and_persists(
    script_repository: ScriptRepository,
) -> None:
    research = StubResearch([_result("Top AI tool", 92)])
    planning = StubPlanning()
    script = StubScript()

    orch = ContentOrchestrator(
        research=research,
        planning=planning,
        script=script,
        repository=script_repository,
        config={},
    )
    status = await orch.run()
    assert status.status == "completed"
    assert status.content_plan is not None
    assert status.script_document is not None
    assert status.script_document.title == "AI automation for YouTube creators"
    assert script.called_with is not None
    assert script.called_with.topic == "AI automation for YouTube creators"

    stored = script_repository.get_latest_script()
    assert stored is not None
    assert stored.id == status.script_document.id


async def test_orchestrator_without_script_stage_still_works(
    script_repository: ScriptRepository,
) -> None:
    orch = ContentOrchestrator(
        research=StubResearch([_result("X", 70)]),
        planning=StubPlanning(),
        script=None,
        repository=script_repository,
        config={},
    )
    status = await orch.run()
    assert status.status == "completed"
    assert status.script_document is None
    assert script_repository.get_latest_script() is None
