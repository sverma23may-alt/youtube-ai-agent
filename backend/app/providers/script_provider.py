"""Script generation provider abstraction.

A ``ScriptProvider`` is the swappable AI backend that turns a rendered prompt
into raw text. Concrete providers (Nemotron, Gemini, OpenAI, Claude, HY3) only
need to implement ``_complete(prompt) -> str``; the network call is isolated
there so tests can subclass and override it without live calls.

Adding a new provider requires no change to the Script Agent or Script Service.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ScriptProvider(ABC):
    """Contract every script-generation provider implements."""

    #: Unique provider name, used for configuration and audit metadata.
    name: str = "base"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    @property
    def enabled(self) -> bool:
        """Return True when this provider is selected in configuration."""
        selected = self._config.get("script.provider")
        if not selected:
            return self.name == "nemotron"
        return selected == self.name

    @property
    def model(self) -> str:
        """Return the model identifier used by this provider."""
        return str(self._config.get(f"script.{self.name}.model", "default"))

    @abstractmethod
    def complete(self, prompt: str) -> str:
        """Synchronously generate text from a rendered prompt.

        Implementations should raise ``ProviderUnavailable`` on transport or
        API errors so the Script Agent can fail gracefully.
        """

    # --- shared helpers -------------------------------------------------

    def _temperature(self) -> float:
        try:
            return float(self._config.get("script.temperature", 0.7))
        except (TypeError, ValueError):
            return 0.7

    def _max_tokens(self) -> int:
        try:
            return int(self._config.get("script.max_tokens", 1024))
        except (TypeError, ValueError):
            return 1024


class ProviderUnavailable(Exception):
    """Raised when a script provider cannot fulfil a request."""

    def __init__(self, provider: str, reason: str) -> None:
        super().__init__(f"Script provider '{provider}' unavailable: {reason}")
        self.provider = provider
        self.reason = reason


_PROVIDER_REGISTRY: dict[str, type[ScriptProvider]] = {}


def register_provider(cls: type[ScriptProvider]) -> type[ScriptProvider]:
    """Decorator registering a provider class by its ``name``."""
    _PROVIDER_REGISTRY[cls.name] = cls
    return cls


def get_script_provider(config: dict[str, Any] | None = None) -> ScriptProvider:
    """Return the configured script provider (defaults to Nemotron)."""
    config = config or {}
    name = str(config.get("script.provider", "nemotron") or "nemotron")
    provider_cls = _PROVIDER_REGISTRY.get(name)
    if provider_cls is None:
        # Fall back to Nemotron if an unknown provider is configured.
        provider_cls = _PROVIDER_REGISTRY.get("nemotron", None)
    if provider_cls is None:
        raise ProviderUnavailable(name, "no provider implementation registered")
    return provider_cls(config)
