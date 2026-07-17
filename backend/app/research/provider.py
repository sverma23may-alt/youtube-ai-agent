"""Research provider contract and base utilities.

A provider is an independent, swappable source of candidate video topics. New
providers (Reddit, RSS, X, ...) can be added by subclassing ``ResearchProvider``
without changing the Research Agent or any other component.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..schemas import CompetitionLevel, ResearchResult


class ResearchProvider(ABC):
    """Contract every research provider implements."""

    #: Unique provider name used for configuration and result attribution.
    name: str = "base"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    @property
    def enabled(self) -> bool:
        """Return True when this provider is enabled in configuration."""
        enabled = self._config.get("research.enabled_providers")
        if not enabled:
            return True
        if isinstance(enabled, (list, tuple, set)):
            return self.name in enabled
        return True

    @abstractmethod
    async def collect(self) -> list[ResearchResult]:
        """Return normalized research results for this provider."""

    # --- shared helpers -------------------------------------------------

    def _int(self, value: Any, default: int = 0) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    def _competition(self, value: Any) -> CompetitionLevel:
        if isinstance(value, CompetitionLevel):
            return value
        try:
            return CompetitionLevel(str(value).lower())
        except ValueError:
            return CompetitionLevel.UNKNOWN

    def _language(self) -> str:
        return str(self._config.get("research.language", "en"))


def default_providers(config: dict[str, Any] | None = None) -> list[ResearchProvider]:
    """Return the built-in provider set (extensible without agent changes)."""
    from .providers.google_news import GoogleNewsProvider
    from .providers.google_trends import GoogleTrendsProvider
    from .providers.youtube_search import YouTubeSearchProvider

    return [
        GoogleTrendsProvider(config),
        YouTubeSearchProvider(config),
        GoogleNewsProvider(config),
    ]
