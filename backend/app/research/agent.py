"""Research Agent.

Responsibility: collect candidate video topics from all configured research
providers, normalize every result into the common ``ResearchResult`` schema,
and return the combined, de-duplicated list.

The agent contains no provider-specific logic and no persistence logic; those
live in providers and the repository respectively. It is independently
testable by injecting a list of providers.
"""

from __future__ import annotations

from typing import Any

from .provider import ResearchProvider, default_providers
from ..schemas import ResearchResult
from ..logging import ExecutionLogger


class ResearchAgent:
    """Collect and normalize candidate topics from research providers."""

    def __init__(
        self,
        providers: list[ResearchProvider] | None = None,
        config: dict[str, Any] | None = None,
        logger: ExecutionLogger | None = None,
    ) -> None:
        self._config = config or {}
        self._providers = providers if providers is not None else default_providers(self._config)
        self._logger = logger

    async def run(self) -> list[ResearchResult]:
        """Run every enabled provider and return normalized results.

        A failing provider is logged (warning) and skipped so one bad source
        never blocks the whole research pass.
        """
        collected: list[ResearchResult] = []
        min_trend = int(self._config.get("research.min_trend_score", 0) or 0)

        for provider in self._providers:
            if not provider.enabled:
                continue
            try:
                results = await provider.collect()
            except Exception as exc:
                if self._logger is not None:
                    self._logger.warning(f"provider {provider.name} failed: {exc}")
                continue

            for result in results:
                if result.trend_score < min_trend:
                    continue
                collected.append(result)

        return self._deduplicate(collected)

    def _deduplicate(self, results: list[ResearchResult]) -> list[ResearchResult]:
        """Drop exact duplicates by (title, source)."""
        seen: set[tuple[str, str]] = set()
        unique: list[ResearchResult] = []
        for result in results:
            key = (result.title.strip().lower(), result.source)
            if key in seen:
                continue
            seen.add(key)
            unique.append(result)
        return unique
