"""Nemotron script-generation provider.

Implements the ``ScriptProvider`` contract against an OpenAI-compatible chat
completions endpoint (Nemotron is exposed through such an API). The live HTTP
call is isolated in ``_complete`` so tests can subclass and override it.

If no endpoint or API key is configured, the provider still loads (so the
script pipeline can run in development/tests) but ``_complete`` raises
``ProviderUnavailable`` to signal that real generation is not wired up.
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from .script_provider import ProviderUnavailable, ScriptProvider, register_provider


@register_provider
class NemotronProvider(ScriptProvider):
    """Generate script text via the Nemotron chat completions endpoint."""

    name = "nemotron"

    def complete(self, prompt: str) -> str:
        """Send the prompt to Nemotron and return the generated text."""
        endpoint = str(self._config.get("script.nemotron.endpoint", ""))
        api_key = self._config.get("script.nemotron.api_key")
        model = self.model
        if not endpoint or not api_key:
            raise ProviderUnavailable(
                self.name,
                "missing endpoint or api_key; set script.nemotron.endpoint / script.nemotron.api_key",
            )
        try:
            return self._call(endpoint, api_key, model, prompt)
        except ProviderUnavailable:
            raise
        except Exception as exc:  # pragma: no cover - defensive transport boundary
            raise ProviderUnavailable(self.name, str(exc)) from exc

    def _call(self, endpoint: str, api_key: str, model: str, prompt: str) -> str:
        """Perform the HTTP request. Override in tests to avoid live calls."""
        timeout = float(self._config.get("script.timeout", 30))
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self._temperature(),
            "max_tokens": self._max_tokens(),
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=timeout) as client:
            response = client.post(endpoint, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        return self._extract_text(data)

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        """Pull the generated text out of a chat completions response."""
        try:
            return str(data["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailable("nemotron", f"unexpected response shape: {exc}") from exc
