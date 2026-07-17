"""Production REST endpoints.

Thin HTTP layer over the Production Service. All production orchestration lives
in the service / queue / worker; these handlers only adapt requests/responses.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_production_service
from ..models.video_job import VideoJob, VideoPackage
from ..services.production_service import ProductionService


router = APIRouter(prefix="/production", tags=["production"])


@router.post("/jobs", response_model=dict[str, Any])
async def enqueue_job(
    payload: dict[str, Any] | None = None,
    service: ProductionService = Depends(get_production_service),
) -> dict[str, Any]:
    """Enqueue a production job. Use ``{"script_id": "..."}`` or omit to use the latest script."""
    payload = payload or {}
    script_id = payload.get("script_id")
    config = payload.get("config")
    if script_id:
        job = service.enqueue(script_id, config)
    else:
        try:
            job = service.enqueue_latest(config)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": "queued", "job": job.model_dump(mode="json")}


@router.get("/jobs", response_model=list[dict[str, Any]])
async def list_jobs(
    service: ProductionService = Depends(get_production_service),
) -> list[dict[str, Any]]:
    """Return recent production jobs."""
    return [j.model_dump(mode="json") for j in service.list_jobs()]


@router.get("/jobs/{job_id}", response_model=dict[str, Any])
async def get_job(
    job_id: str,
    service: ProductionService = Depends(get_production_service),
) -> dict[str, Any]:
    """Return a production job by id."""
    job = service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job.model_dump(mode="json")


@router.post("/jobs/{job_id}/run", response_model=dict[str, Any])
async def run_job(
    job_id: str,
    service: ProductionService = Depends(get_production_service),
) -> dict[str, Any]:
    """Process a specific production job (mock rendering in Sprint 4.1)."""
    try:
        job = service.process_job(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "status": job.status.value,
        "job_id": job.id,
        "error": job.error,
    }


@router.get("/packages", response_model=list[dict[str, Any]])
async def list_packages(
    service: ProductionService = Depends(get_production_service),
) -> list[dict[str, Any]]:
    """Return recent produced video packages."""
    return [p.model_dump(mode="json") for p in service.list_packages()]


@router.get("/packages/{package_id}", response_model=dict[str, Any])
async def get_package(
    package_id: str,
    service: ProductionService = Depends(get_production_service),
) -> dict[str, Any]:
    """Return a produced package by id."""
    pkg = service.get_package(package_id)
    if pkg is None:
        raise HTTPException(status_code=404, detail="Package not found")
    return pkg.model_dump(mode="json")
