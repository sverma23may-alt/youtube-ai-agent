"""Unit tests for the Manager / Orchestrator (no live providers, mocks)."""

from __future__ import annotations

from app.orchestrator import ContentOrchestrator, OrchestrationStatus
from app.research.agent import ResearchAgent
from app.schemas import CompetitionLevel, ContentPlan, ResearchResult, VideoType


class StubResearch:
    """Research stage double returning fixed results."""

    def __init__(self, results: list[ResearchResult]) -> None:
        self._results = results

    async def run(self) -> list[ResearchResult]:
        return list(self._results)


class StubPlanning:
    """Planning stage double returning a fixed plan."""

    def __init__(self, plan: ContentPlan) -> None:
        self._plan = plan

    def plan(self, results: list[ResearchResult]) -> ContentPlan:
        return self._plan


def _result(title: str, trend: int) -> ResearchResult:
    return ResearchResult(
        title=title,
        source="stub",
        category="tech",
        trend_score=trend,
        competition=CompetitionLevel.LOW,
    )


def _plan() -> ContentPlan:
    return ContentPlan(
        topic="Stub topic",
        priority=90,
        reason="stub",
        video_type=VideoType.SHORT,
        estimated_duration=60,
        audience="tech",
        recommended_upload_time="18:00",
    )


async def test_orchestrator_runs_research_then_planning() -> None:
    orch = ContentOrchestrator(
        research=StubResearch([_result("A", 90), _result("B", 80)]),
        planning=StubPlanning(_plan()),
        repository=None,
        config={},
    )
    status = await orch.run()
    assert isinstance(status, OrchestrationStatus)
    assert status.research_count == 2
    assert status.content_plan is not None
    assert status.content_plan.topic == "Stub topic"
    assert status.status == "completed"
    assert status.duration_ms is not None


async def test_orchestrator_persists_when_repository_present(repository) -> None:
    orch = ContentOrchestrator(
        research=StubResearch([_result("A", 90)]),
        planning=StubPlanning(_plan()),
        repository=repository,
        config={},
    )
    status = await orch.run()
    assert status.status == "completed"
    assert len(repository.list_research()) == 1
    assert repository.get_latest_plan() is not None
    assert repository.get_latest_plan().topic == "Stub topic"


async def test_orchestrator_handles_failure_gracefully() -> None:
    class BoomResearch:
        async def run(self) -> list[ResearchResult]:
            raise RuntimeError("research exploded")

    orch = ContentOrchestrator(research=BoomResearch(), planning=StubPlanning(_plan()), repository=None, config={})
    status = await orch.run()
    assert status.status == "failed"
    assert status.content_plan is None
