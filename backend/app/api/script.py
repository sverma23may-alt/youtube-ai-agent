"""Script REST endpoints.

Thin HTTP layer over the Script Service. Business logic lives in the Script
Agent / Service, never in the route handlers.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_script_repository, get_script_service
from ..repositories.script_repository import ScriptRepository
from ..services.script_service import ScriptService


router = APIRouter(prefix="/script", tags=["script"])


@router.post("/run", response_model=dict[str, Any])
async def run_script(
    script_service: ScriptService = Depends(get_script_service),
    repository: ScriptRepository = Depends(get_script_repository),
) -> dict[str, Any]:
    """Generate a script for the latest content plan and store it.

    The service generates a script from the most recent stored ContentPlan.
    """
    plan = repository.get_latest_plan()
    if plan is None:
        raise HTTPException(
            status_code=404,
            detail="No content plan available to script. Run /planning/run first.",
        )
    doc = script_service.generate(plan)
    return {
        "status": "completed",
        "script_id": doc.id,
        "provider": doc.provider,
        "model": doc.model,
        "document": doc.model_dump(mode="json"),
    }


@router.get("/latest", response_model=dict[str, Any] | None)
async def latest_script(
    repository: ScriptRepository = Depends(get_script_repository),
) -> dict[str, Any] | None:
    """Return the most recently generated script document."""
    doc = repository.get_latest_script()
    return doc.model_dump(mode="json") if doc else None


@router.get("/{script_id}", response_model=dict[str, Any] | None)
async def get_script(
    script_id: str,
    repository: ScriptRepository = Depends(get_script_repository),
) -> dict[str, Any] | None:
    """Return a script document by id."""
    doc = repository.get_script(script_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Script not found")
    return doc.model_dump(mode="json")
