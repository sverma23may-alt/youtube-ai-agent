"""Script Service.

Thin service-layer facade over the Script Agent and the Script Repository. Keeps
business orchestration out of API routes and out of the agent itself: the
service selects the configured provider, runs the agent, and persists the
result. API routes depend only on this service.
"""

from __future__ import annotations

from typing import Any

from ..agents.script_agent import ScriptAgent
from ..logging import ExecutionLogger
from ..models.script_document import ScriptDocument
from ..providers.script_provider import ProviderUnavailable, ScriptProvider, get_script_provider
from ..repositories.script_repository import ScriptRepository
from ..schemas import ContentPlan


class ScriptService:
    """Generate and persist a ScriptDocument from a ContentPlan."""

    def __init__(
        self,
        repository: ScriptRepository,
        provider: ScriptProvider | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._repository = repository
        self._provider = provider or get_script_provider(config)
        self._config = config or {}

    def generate(self, plan: ContentPlan) -> ScriptDocument:
        """Run the script pipeline for a plan and persist the document."""
        logger = ExecutionLogger("script_generation", self._repository)
        try:
            agent = ScriptAgent(self._provider, config=self._config, logger=logger)
            doc = agent.generate(plan)
            stored = self._repository.save_script(doc)
            logger.add_metadata("script_id", stored.id)
            logger.add_metadata("provider", self._provider.name)
            logger.add_metadata("model", self._provider.model)
            logger.finish("completed")
            return stored
        except ProviderUnavailable as exc:
            logger.error(exc.reason)
            logger.finish("failed")
            raise
        except Exception as exc:
            logger.error(str(exc))
            logger.finish("failed")
            raise
