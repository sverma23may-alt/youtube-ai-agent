"""YouTube Search research provider.

Discovers candidate video topics by searching YouTube for trending queries in
the configured niche. The live API call is isolated in ``_search`` so tests
can override it. Without a configured API key the provider yields no results.
"""

from __future__ import annotations

from typing import Any

import httpx

from ..provider import ResearchProvider
from ...schemas import CompetitionLevel, ResearchResult


class YouTubeSearchProvider(ResearchProvider):
    """Collect candidate topics from YouTube search."""

    name = "youtube_search"

    ENDPOINT = "https://www.googleapis.com/youtube/v3/search"

    async def collect(self) -> list[ResearchResult]:
        if not self.enabled:
            return []
        max_results = int(self._config.get("research.max_results", 20))
        try:
            raw = await self._search(max_results)
        except Exception as exc:  # pragma: no cover - defensive boundary
            from ..providers.google_trends import ProviderUnavailable

            raise ProviderUnavailable(self.name, str(exc))

        results: list[ResearchResult] = []
        for item in raw[:max_results]:
            snippet = item.get("snippet", {}) or {}
            results.append(
                ResearchResult(
                    title=str(item.get("title", snippet.get("title", ""))),
                    source=self.name,
                    category=str(item.get("category", "youtube")),
                    trend_score=self._int(item.get("trend_score", 70), 70),
                    competition=CompetitionLevel.HIGH,
                    published_at=None,
                    url=str(item.get("url", "")),
                    summary=str(snippet.get("description", "")),
                    extra={"video_id": item.get("video_id")},
                )
            )
        return results

    async def _search(self, max_results: int) -> list[dict[str, Any]]:
        """Query the YouTube Data API. Override in tests to avoid live calls."""
        api_key = self._config.get("youtube.api_key")
        if not api_key:
            return []
        params = {
            "part": "snippet",
            "q": self._config.get("research.query", "trending"),
            "type": "video",
            "maxResults": min(max_results, 50),
            "relevanceLanguage": self._language(),
            "key": api_key,
        }
        timeout = float(self._config.get("http.timeout", 10))
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(self.ENDPOINT, params=params)
            response.raise_for_status()
            payload = response.json()
        return payload.get("items", [])
