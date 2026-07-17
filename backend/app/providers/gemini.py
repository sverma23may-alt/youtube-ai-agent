"""Gemini script-generation provider.

Implements the ``ScriptProvider`` contract against Google's Generative Language
REST API. The live HTTP call is isolated in ``_call`` so tests can subclass
and override it.

If no API key is configured, the provider still loads (so the script pipeline
can run in development/tests) but ``_call`` raises ``ProviderUnavailable``
to signal that real generation is not wired up.
"""

from __future__ import annotations

from typing import Any

import httpx

from .script_provider import ProviderUnavailable, ScriptProvider, register_provider


@register_provider
class GeminiProvider(ScriptProvider):
    """Generate script text via the Gemini API."""

    name = "gemini"

    def complete(self, prompt: str) -> str:
        """Send the prompt to Gemini and return the generated text."""
        api_key = str(self._config.get("script.gemini.api_key", ""))
        model = self.model
        if not api_key:
            raise ProviderUnavailable(
                self.name,
                "missing api_key; set script.gemini.api_key",
            )
        try:
            return self._call(api_key, model, prompt)
        except ProviderUnavailable:
            raise
        except Exception as exc:  # pragma: no cover - defensive transport boundary
            raise ProviderUnavailable(self.name, str(exc)) from exc

    def _call(self, api_key: str, model: str, prompt: str) -> str:
        """Perform the HTTP request. Override in tests to avoid live calls."""
        timeout = float(self._config.get("script.timeout", 30))
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": self._temperature(),
                "maxOutputTokens": self._max_tokens(),
            },
        }
        params = {"key": api_key}
        headers = {"Content-Type": "application/json"}
        with httpx.Client(timeout=timeout) as client:
            response = client.post(endpoint, json=payload, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
        return self._extract_text(data)

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        """Pull the generated text out of a Gemini API response."""
        try:
            return str(
                data["candidates"][0]["content"]["parts"][0]["text"]
            ).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailable("gemini", f"unexpected response shape: {exc}") from exc
