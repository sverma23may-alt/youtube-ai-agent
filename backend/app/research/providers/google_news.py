"""Google News research provider.

Collects candidate topics from Google News search RSS. The fetch is isolated
in ``_fetch_feed`` so tests can override it with fixture data (no live calls).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote

import httpx

from ..provider import ResearchProvider
from ...schemas import CompetitionLevel, ResearchResult


class GoogleNewsProvider(ResearchProvider):
    """Collect candidate topics from Google News."""

    name = "google_news"

    async def collect(self) -> list[ResearchResult]:
        if not self.enabled:
            return []
        max_results = int(self._config.get("research.max_results", 20))
        try:
            raw = await self._fetch_feed()
        except Exception as exc:  # pragma: no cover - defensive boundary
            from ..providers.google_trends import ProviderUnavailable

            raise ProviderUnavailable(self.name, str(exc))

        results: list[ResearchResult] = []
        for item in raw[:max_results]:
            results.append(
                ResearchResult(
                    title=str(item.get("title", "")),
                    source=self.name,
                    category=str(item.get("category", "news")),
                    trend_score=self._int(item.get("trend_score", 60), 60),
                    competition=CompetitionLevel.MEDIUM,
                    published_at=item.get("published_at"),
                    url=str(item.get("url", "")),
                    summary=str(item.get("summary", "")),
                )
            )
        return results

    async def _fetch_feed(self) -> list[dict[str, Any]]:
        """Fetch and parse the Google News RSS feed. Override in tests."""
        endpoint = str(self._config.get("google.news_endpoint", ""))
        query = self._config.get("research.query", "technology")
        if not endpoint:
            return []
        url = f"{endpoint}?q={quote(query)}&hl={self._language()}"
        timeout = float(self._config.get("http.timeout", 10))
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            response.raise_for_status()
            content = response.text
        return self._parse_rss(content)

    def _parse_rss(self, content: str) -> list[dict[str, Any]]:
        root = ET.fromstring(content)
        items: list[dict[str, Any]] = []
        for entry in root.findall(".//item"):
            title_el = entry.find("title")
            link_el = entry.find("link")
            desc_el = entry.find("description")
            date_el = entry.find("pubDate")
            published = None
            if date_el is not None and date_el.text:
                try:
                    published = parsedate_to_datetime(date_el.text)
                except (TypeError, ValueError):
                    published = None
            items.append(
                {
                    "title": title_el.text if title_el is not None else "",
                    "url": link_el.text if link_el is not None else "",
                    "summary": desc_el.text if desc_el is not None else "",
                    "published_at": published,
                }
            )
        return items
