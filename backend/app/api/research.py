"""Research REST endpoints.

Thin HTTP layer. All business logic lives in the Research Agent / orchestrator;
these routes only adapt requests/responses and delegate to injected services.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends

from ..dependencies import get_orchestrator, get_repository
from ..db.repository import Repository
from ..orchestrator import ContentOrchestrator
from ..schemas import ResearchResult

router = APIRouter(prefix="/research", tags=["research"])


@router.get("", response_model=list[ResearchResult])
async def list_research(repository: Repository = Depends(get_repository)) -> list[ResearchResult]:
    """Return stored research results."""
    return repository.list_research()


@router.post("/run", response_model=dict[str, Any])
async def run_research(
    background: BackgroundTasks,
    orchestrator: ContentOrchestrator = Depends(get_orchestrator),
) -> dict[str, Any]:
    """Run the research + planning pipeline and return a status summary.

    The heavy work runs synchronously within the request for clarity and
    testability; ``BackgroundTasks`` is available for async offloading later.
    """
    status = await orchestrator.run()
    return {
        "execution_id": status.execution_id,
        "research_count": status.research_count,
        "status": status.status,
        "duration_ms": status.duration_ms,
        "warnings": status.warnings or [],
        "topic": status.content_plan.topic if status.content_plan else None,
    }
