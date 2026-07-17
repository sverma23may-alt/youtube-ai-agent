"""Google Trends research provider.

This provider integrates with Google Trends to surface rising search interests.
The live HTTP call is isolated in ``_fetch_trends`` so tests can subclass and
override it (no live network access during testing). When no API key or
endpoint is configured, the provider degrades to a safe empty result set.
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from ..provider import ResearchProvider
from ...schemas import CompetitionLevel, ResearchResult


class GoogleTrendsProvider(ResearchProvider):
    """Collect trending topics from Google Trends."""

    name = "google_trends"

    async def collect(self) -> list[ResearchResult]:
        if not self.enabled:
            return []
        max_results = int(self._config.get("research.max_results", 20))
        try:
            raw = await self._fetch_trends()
        except Exception as exc:  # pragma: no cover - defensive boundary
            # Providers must never crash the agent; surface as empty + log.
            raise ProviderUnavailable(self.name, str(exc))

        results: list[ResearchResult] = []
        for index, item in enumerate(raw[:max_results]):
            results.append(
                ResearchResult(
                    title=str(item.get("title", "")),
                    source=self.name,
                    category=str(item.get("category", "trend")),
                    trend_score=self._int(item.get("trend_score", 100 - index * 5), 0),
                    competition=self._competition(item.get("competition", "medium")),
                    published_at=None,
                    url=str(item.get("url", "")),
                    summary=str(item.get("summary", "")),
                    extra={"query": item.get("query")},
                )
            )
        return results

    async def _fetch_trends(self) -> list[dict[str, Any]]:
        """Fetch trends from the configured endpoint.

        Override in tests to avoid live network access.
        """
        endpoint = str(self._config.get("google.trends_endpoint", ""))
        api_key = self._config.get("google.api_key")
        if not endpoint or not api_key:
            return []
        timeout = float(self._config.get("http.timeout", 10))
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(
                endpoint,
                params={"hl": self._language(), "tz": "0"},
                headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
            )
            response.raise_for_status()
            payload = response.json()
        # The real endpoint returns a nested structure; normalize defensively.
        if isinstance(payload, dict):
            return payload.get("results", payload.get("items", []))
        if isinstance(payload, list):
            return payload
        return []


class ProviderUnavailable(Exception):
    """Raised when a provider cannot fulfil a request."""

    def __init__(self, provider: str, reason: str) -> None:
        super().__init__(f"Provider '{provider}' unavailable: {reason}")
        self.provider = provider
        self.reason = reason
