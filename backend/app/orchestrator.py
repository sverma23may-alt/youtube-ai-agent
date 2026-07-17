"""Manager / Orchestrator.

Runs the Research Agent, receives its results, passes them to the Planning
Agent, stores the Content Plan, and returns a status summary.

The orchestrator depends only on injected abstractions:
    - a ResearchAgent (or any callable returning results)
    - a PlanningAgent (or any callable returning a ContentPlan)
    - a Repository (persistence boundary)
    - a Database session factory (for transactional storage)

Because every dependency is injected, the orchestrator is reusable by future
agents and trivially testable with fakes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .db.repository import Repository
from .logging import ExecutionLogger
from .models.script_document import ScriptDocument
from .planning.agent import PlanningAgent
from .research.agent import ResearchAgent
from .schemas import ContentPlan, ExecutionLog, ResearchResult


class ResearchRunner(Protocol):
    """Callable research stage contract."""

    async def run(self) -> list[ResearchResult]: ...


class PlanningRunner(Protocol):
    """Callable planning stage contract."""

    def plan(self, results: list[ResearchResult]) -> ContentPlan: ...


class ScriptRunner(Protocol):
    """Callable script stage contract."""

    def generate(self, plan: ContentPlan) -> ScriptDocument: ...


@dataclass
class OrchestrationStatus:
    """Summary returned by the orchestrator after a run."""

    execution_id: str
    research_count: int
    content_plan: ContentPlan | None
    script_document: ScriptDocument | None = None
    status: str = "completed"
    duration_ms: float | None = None
    warnings: list[str] = None  # type: ignore[assignment]


class ContentOrchestrator:
    """Coordinate Research -> Planning -> Script -> Store and report status."""

    def __init__(
        self,
        research: ResearchRunner | None = None,
        planning: PlanningRunner | None = None,
        script: ScriptRunner | None = None,
        repository: Repository | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._research = research or ResearchAgent(config=config)
        self._planning = planning or PlanningAgent(config=config)
        self._script = script
        self._repository = repository
        self._config = config or {}

    async def run(self) -> OrchestrationStatus:
        """Execute the full pipeline and persist results."""
        exec_logger = ExecutionLogger("content_pipeline", self._repository)
        try:
            results = await self._research.run()
            exec_logger.add_metadata("research_count", len(results))

            if self._repository is not None:
                self._repository.save_research_results(exec_logger.execution_id, results)

            plan = self._planning.plan(results)
            if self._repository is not None:
                self._repository.save_content_plan(plan, exec_logger.execution_id)

            script_doc: ScriptDocument | None = None
            if self._script is not None:
                script_doc = self._script.generate(plan)
                if self._repository is not None and isinstance(self._repository, _ScriptCapable):
                    self._repository.save_script(script_doc)
                exec_logger.add_metadata("script_id", script_doc.id if script_doc else None)

            exec_logger.add_metadata("topic", plan.topic)
            log = exec_logger.finish("completed")
            return OrchestrationStatus(
                execution_id=log.id,
                research_count=len(results),
                content_plan=plan,
                script_document=script_doc,
                status=log.status,
                duration_ms=log.duration_ms,
                warnings=list(log.warnings),
            )
        except Exception as exc:
            exec_logger.error(str(exc))
            log = exec_logger.finish("failed")
            return OrchestrationStatus(
                execution_id=log.id,
                research_count=0,
                content_plan=None,
                script_document=None,
                status=log.status,
                duration_ms=log.duration_ms,
                warnings=list(log.warnings),
            )


# Marker used to detect repositories that can persist scripts without a hard
# import cycle (the orchestrator only needs the optional method).
from .repositories.script_repository import ScriptRepository as _ScriptCapable  # noqa: E402

