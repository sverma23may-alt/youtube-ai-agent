"""Planning Agent.

Responsibility: receive all research results and turn them into a single
structured ``ContentPlan``.

Pipeline:
    1. remove duplicates (by normalized title)
    2. score every topic (weighted: trend, competition, freshness, category fit)
    3. rank by score
    4. reject weak topics below the minimum priority threshold
    5. choose the best topic and build a ContentPlan

The agent is pure business logic with no I/O and no framework dependencies, so
it is independently unit-testable.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..schemas import CompetitionLevel, ContentPlan, ResearchResult, VideoType
from ..logging import ExecutionLogger


class PlanningAgent:
    """Score, rank, reject, and select the best topic into a ContentPlan."""

    def __init__(self, config: dict[str, Any] | None = None, logger: ExecutionLogger | None = None) -> None:
        self._config = config or {}
        self._logger = logger

    # Default scoring weights (sum to 1.0). Overridable via config.
    DEFAULT_WEIGHTS: dict[str, float] = {
        "trend": 0.4,
        "competition": 0.25,
        "freshness": 0.2,
        "category_fit": 0.15,
    }

    def plan(self, results: list[ResearchResult]) -> ContentPlan:
        """Produce a ContentPlan from research results."""
        unique = self.remove_duplicates(results)
        scored = [(topic, self.score(topic)) for topic in unique]
        ranked = sorted(scored, key=lambda pair: pair[1], reverse=True)

        min_priority = int(self._config.get("planning.min_priority", 50) or 50)
        accepted = [(topic, score) for topic, score in ranked if score >= min_priority]

        if self._logger is not None:
            self._logger.add_metadata("candidates", len(unique))
            self._logger.add_metadata("accepted", len(accepted))

        if not accepted:
            if self._logger is not None:
                self._logger.warning("No topic met the minimum priority threshold")
            fallback = ranked[0] if ranked else (None, 0)
            chosen_topic = fallback[0]
            if chosen_topic is None:
                # Defensive: nothing to plan.
                return ContentPlan(
                    topic="No suitable topic found",
                    priority=0,
                    reason="No research results were available to plan from.",
                    video_type=VideoType.SHORT,
                    estimated_duration=60,
                    audience="general",
                    recommended_upload_time="12:00",
                )
            return self._build_plan(chosen_topic, fallback[1], rejected=True)

        top_topic, top_score = accepted[0]
        return self._build_plan(top_topic, top_score, rejected=False)

    # --- pipeline steps -------------------------------------------------

    def remove_duplicates(self, results: list[ResearchResult]) -> list[ResearchResult]:
        """Remove near-duplicate topics by normalized title."""
        seen: set[str] = set()
        unique: list[ResearchResult] = []
        for topic in results:
            key = topic.title.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(topic)
        return unique

    def score(self, topic: ResearchResult) -> int:
        """Return a 0-100 priority score for a topic."""
        weights = self._weights()
        value = (
            self._trend(topic) * weights["trend"]
            + self._competition(topic) * weights["competition"]
            + self._freshness(topic) * weights["freshness"]
            + self._category_fit(topic) * weights["category_fit"]
        )
        return int(max(0, min(100, round(value * 100))))

    def rank(self, results: list[ResearchResult]) -> list[tuple[ResearchResult, int]]:
        """Return topics with their scores, sorted best-first."""
        scored = [(topic, self.score(topic)) for topic in results]
        return sorted(scored, key=lambda pair: pair[1], reverse=True)

    def reject_weak(self, scored: list[tuple[ResearchResult, int]]) -> list[tuple[ResearchResult, int]]:
        """Drop topics below the configured minimum priority."""
        min_priority = int(self._config.get("planning.min_priority", 50) or 50)
        return [(topic, score) for topic, score in scored if score >= min_priority]

    # --- scoring factors -------------------------------------------------

    def _weights(self) -> dict[str, float]:
        configured = self._config.get("planning.weights", {}) or {}
        weights = dict(self.DEFAULT_WEIGHTS)
        for key in weights:
            if key in configured:
                weights[key] = float(configured[key])
        total = sum(weights.values())
        if total <= 0:
            return dict(self.DEFAULT_WEIGHTS)
        return {key: value / total for key, value in weights.items()}

    def _trend(self, topic: ResearchResult) -> float:
        return max(0.0, min(1.0, topic.trend_score / 100.0))

    def _competition(self, topic: ResearchResult) -> float:
        # Lower competition is better, so invert for scoring.
        mapping = {
            CompetitionLevel.LOW: 1.0,
            CompetitionLevel.MEDIUM: 0.6,
            CompetitionLevel.HIGH: 0.3,
            CompetitionLevel.UNKNOWN: 0.5,
        }
        return mapping.get(topic.competition, 0.5)

    def _freshness(self, topic: ResearchResult) -> float:
        if topic.published_at is None:
            return 0.5
        age_hours = (datetime.now(timezone.utc) - topic.published_at).total_seconds() / 3600.0
        return max(0.0, 1.0 - min(age_hours, 168.0) / 168.0)

    def _category_fit(self, topic: ResearchResult) -> float:
        preferred = self._config.get("planning.preferred_categories", []) or []
        if not preferred:
            return 0.5
        return 1.0 if topic.category in preferred else 0.2

    # --- plan construction ----------------------------------------------

    def _build_plan(self, topic: ResearchResult, score: int, rejected: bool) -> ContentPlan:
        video_type = VideoType.SHORT if topic.trend_score >= 70 else VideoType.LONG
        duration = 60 if video_type is VideoType.SHORT else 600
        audience = self._audience_for(topic)
        upload_time = self._recommended_upload_time(topic)
        reason = self._reason(topic, score, rejected)
        return ContentPlan(
            topic=topic.title,
            priority=score,
            reason=reason,
            video_type=video_type,
            estimated_duration=duration,
            audience=audience,
            recommended_upload_time=upload_time,
            source=topic.source,
            url=topic.url,
        )

    def _audience_for(self, topic: ResearchResult) -> str:
        base = topic.category.capitalize() if topic.category else "General"
        return f"{base} creators and viewers"

    def _recommended_upload_time(self, topic: ResearchResult) -> str:
        # Simple heuristic: high-trend short content performs best at 18:00.
        return "18:00" if topic.trend_score >= 60 else "12:00"

    def _reason(self, topic: ResearchResult, score: int, rejected: bool) -> str:
        note = " (below threshold; selected as best available)" if rejected else ""
        return (
            f"Trend score {topic.trend_score}/100 with {topic.competition.value} competition "
            f"in '{topic.category}'. Composite priority {score}.{note}"
        )
