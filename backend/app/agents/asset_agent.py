"""Asset Agent.

Responsibility: produce a visual ``Asset`` for each scene of a script. The
agent delegates acquisition to a swappable ``AssetProvider`` (stock video,
AI-generated image/animation). Future providers — Pexels, Pixabay, Unsplash,
or an AI image generator — are added by subclassing ``AssetProvider`` without
touching this agent or the worker.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models.production_artifacts import Asset, AssetKind
from ..models.script_document import ScriptDocument, ScriptScene


class AssetProvider(ABC):
    """Contract every visual-asset provider implements."""

    name: str = "base"

    @abstractmethod
    def acquire(self, scene: ScriptScene, script: ScriptDocument) -> Asset:
        """Return a visual asset for the given scene."""


class AssetAgent:
    """Generate visual assets for every scene of a script."""

    def __init__(self, provider: AssetProvider | None = None, config: dict[str, Any] | None = None) -> None:
        self._provider = provider or MockAssetProvider(config or {})
        self._config = config or {}

    def generate(self, script: ScriptDocument) -> list[Asset]:
        """Produce one asset per scene, preserving scene order."""
        assets: list[Asset] = []
        for scene in script.scenes:
            assets.append(self._provider.acquire(scene, script))
        return assets


class MockAssetProvider(AssetProvider):
    """Deterministic, network-free asset provider for development and tests.

    Emits a stock-style asset reference per scene. Real providers (Pexels,
    Pixabay, Unsplash, AI image gen) override ``acquire`` only.
    """

    name = "mock"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or {}

    def acquire(self, scene: ScriptScene, script: ScriptDocument) -> Asset:
        safe = _slug(script.title)
        kind = AssetKind.STOCK
        prompt = scene.visual_prompt or scene.voiceover
        return Asset(
            scene=scene.scene,
            kind=kind,
            prompt=prompt,
            uri=f"assets/{safe}/scene_{scene.scene}.mp4",
            content_type="video/mp4",
        )


def _slug(value: str) -> str:
    keep = [c if c.isalnum() else "_" for c in (value or "video").lower()]
    return "".join(keep).strip("_") or "video"
