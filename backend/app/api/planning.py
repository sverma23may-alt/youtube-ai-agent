"""Planning REST endpoints.

Thin HTTP layer over the Planning Agent / orchestrator and the repository.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..dependencies import get_orchestrator, get_repository
from ..db.repository import Repository
from ..orchestrator import ContentOrchestrator
from ..schemas import ContentPlan


router = APIRouter(prefix="/planning", tags=["planning"])


@router.get("", response_model=list[ContentPlan])
async def list_plans(repository: Repository = Depends(get_repository)) -> list[ContentPlan]:
    """Return stored content plans."""
    return repository.list_plans()


@router.get("/latest", response_model=ContentPlan | None)
async def latest_plan(repository: Repository = Depends(get_repository)) -> ContentPlan | None:
    """Return the most recently created content plan."""
    return repository.get_latest_plan()


@router.post("/run", response_model=dict[str, Any])
async def run_planning(
    orchestrator: ContentOrchestrator = Depends(get_orchestrator),
) -> dict[str, Any]:
    """Run the full research + planning pipeline and return the resulting plan."""
    status = await orchestrator.run()
    if status.content_plan is None:
        return {
            "execution_id": status.execution_id,
            "status": status.status,
            "error": "Planning produced no content plan",
            "warnings": status.warnings or [],
        }
    plan = status.content_plan
    return {
        "execution_id": status.execution_id,
        "status": status.status,
        "research_count": status.research_count,
        "plan": plan.model_dump(mode="json"),
    }
