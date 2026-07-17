"""Unit tests for the Planning Agent (pure logic, no I/O)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.planning.agent import PlanningAgent
from app.schemas import CompetitionLevel, ContentPlan, ResearchResult, VideoType


def _result(title: str, source: str, trend: int, competition=CompetitionLevel.MEDIUM,
            published: datetime | None = None) -> ResearchResult:
    return ResearchResult(
        title=title,
        source=source,
        category="tech",
        trend_score=trend,
        competition=competition,
        published_at=published or datetime.now(timezone.utc),
    )


def test_remove_duplicates_by_title() -> None:
    agent = PlanningAgent()
    results = [
        _result("Same", "a", 90),
        _result("Same", "b", 80),
        _result("Different", "a", 70),
    ]
    unique = agent.remove_duplicates(results)
    assert len(unique) == 2


def test_score_rewards_trend_and_low_competition() -> None:
    agent = PlanningAgent()
    weak = _result("Weak", "a", 20, CompetitionLevel.HIGH)
    strong = _result("Strong", "a", 95, CompetitionLevel.LOW)
    assert agent.score(strong) > agent.score(weak)


def test_rank_orders_by_score_descending() -> None:
    agent = PlanningAgent()
    results = [_result("A", "a", 30), _result("B", "a", 85), _result("C", "a", 60)]
    ranked = agent.rank(results)
    assert [t.title for t, _ in ranked] == ["B", "C", "A"]


def test_reject_weak_drops_below_threshold() -> None:
    agent = PlanningAgent(config={"planning.min_priority": 50})
    scored = [(_result("Low", "a", 10), 20), (_result("High", "a", 90), 80)]
    accepted = agent.reject_weak(scored)
    assert [t.title for t, _ in accepted] == ["High"]


def test_plan_chooses_best_topic_into_content_plan() -> None:
    agent = PlanningAgent(config={"planning.min_priority": 50})
    results = [
        _result("Low value", "a", 25, CompetitionLevel.HIGH),
        _result("Top AI trend", "google_trends", 95, CompetitionLevel.LOW),
    ]
    plan = agent.plan(results)
    assert isinstance(plan, ContentPlan)
    assert plan.topic == "Top AI trend"
    assert plan.priority >= 50
    assert plan.video_type is VideoType.SHORT
    assert plan.estimated_duration == 60
    assert plan.recommended_upload_time == "18:00"
    assert "trend score 95" in plan.reason.lower()


def test_plan_falls_back_when_all_weak() -> None:
    agent = PlanningAgent(config={"planning.min_priority": 90})
    results = [_result("Only ok", "a", 40, CompetitionLevel.MEDIUM)]
    plan = agent.plan(results)
    assert plan.topic == "Only ok"
    assert "below threshold" in plan.reason
