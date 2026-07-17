"""Research package: agent, provider contract, and built-in providers."""

from __future__ import annotations

from .agent import ResearchAgent
from .provider import ResearchProvider, default_providers

__all__ = ["ResearchAgent", "ResearchProvider", "default_providers"]
