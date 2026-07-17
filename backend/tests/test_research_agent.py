"""Unit tests for the Research Agent and its providers (no live calls)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.research.agent import ResearchAgent
from app.research.provider import ResearchProvider
from app.research.providers.google_news import GoogleNewsProvider
from app.research.providers.google_trends import GoogleTrendsProvider, ProviderUnavailable
from app.research.providers.youtube_search import YouTubeSearchProvider
from app.schemas import CompetitionLevel, ResearchResult


class FakeProvider(ResearchProvider):
    """Configurable provider test double."""

    name = "fake"

    def __init__(self, results: list[ResearchResult], config=None, fail=False) -> None:
        super().__init__(config)
        self._results = results
        self._fail = fail

    async def collect(self) -> list[ResearchResult]:
        if self._fail:
            raise RuntimeError("boom")
        return list(self._results)


def _result(title: str, source: str, trend: int) -> ResearchResult:
    return ResearchResult(
        title=title,
        source=source,
        category="tech",
        trend_score=trend,
        competition=CompetitionLevel.MEDIUM,
    )


async def test_agent_combines_and_dedupes_providers() -> None:
    p1 = FakeProvider([_result("Alpha", "fake", 90), _result("Beta", "fake", 40)])
    p2 = FakeProvider([_result("Alpha", "fake", 90), _result("Gamma", "fake", 70)])
    agent = ResearchAgent(providers=[p1, p2])
    results = await agent.run()
    titles = {r.title for r in results}
    assert titles == {"Alpha", "Beta", "Gamma"}
    assert len(results) == 3


async def test_agent_skips_failing_provider_and_continues() -> None:
    good = FakeProvider([_result("Alpha", "fake", 90)])
    bad = FakeProvider([], fail=True)
    agent = ResearchAgent(providers=[bad, good])
    results = await agent.run()
    assert [r.title for r in results] == ["Alpha"]


async def test_agent_applies_min_trend_score_filter() -> None:
    agent = ResearchAgent(providers=[FakeProvider([_result("Low", "fake", 5), _result("High", "fake", 80)])],
                          config={"research.min_trend_score": 50})
    results = await agent.run()
    assert [r.title for r in results] == ["High"]


def test_google_trends_returns_empty_without_api_key() -> None:
    provider = GoogleTrendsProvider(config={})
    assert provider.enabled is True
    import asyncio

    results = asyncio.run(provider.collect())
    assert results == []


def test_youtube_search_returns_empty_without_api_key() -> None:
    provider = YouTubeSearchProvider(config={})
    import asyncio

    assert asyncio.run(provider.collect()) == []


def test_google_news_parses_rss_without_live_call() -> None:
    provider = GoogleNewsProvider(config={})
    rss = """<?xml version="1.0"?><rss version="2.0"><channel>
        <item><title>News topic A</title><link>https://news/1</link>
        <description>Summary A</description><pubDate>Mon, 01 Jan 2026 10:00:00 +0000</pubDate></item>
        <item><title>News topic B</title><link>https://news/2</link>
        <description>Summary B</description><pubDate>Mon, 01 Jan 2026 10:00:00 +0000</pubDate></item>
    </channel></rss>"""
    items = provider._parse_rss(rss)
    assert len(items) == 2
    assert items[0]["title"] == "News topic A"
    assert items[0]["url"] == "https://news/1"


def test_provider_unavailable_carries_name() -> None:
    exc = ProviderUnavailable("google_trends", "timeout")
    assert exc.provider == "google_trends"
    assert "timeout" in str(exc)
