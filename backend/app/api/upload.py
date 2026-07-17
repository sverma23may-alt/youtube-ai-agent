"""Upload REST endpoints.

Thin HTTP layer over the Upload Service. All production orchestration lives
in the service / worker; these handlers only adapt requests/responses.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_upload_service
from ..models.upload_job import UploadJob, UploadMetadata, UploadStatus
from ..services.upload_service import UploadService


router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/youtube", response_model=dict[str, Any])
async def enqueue_upload(
    payload: dict[str, Any] | None = None,
    service: UploadService = Depends(get_upload_service),
) -> dict[str, Any]:
    """Enqueue a YouTube upload job.

    Body:
        - package_id (optional): VideoPackage ID to upload. If omitted, uses latest.
        - metadata (optional): Override upload metadata (title, description, etc.)
    """
    payload = payload or {}
    package_id = payload.get("package_id")
    metadata_dict = payload.get("metadata")

    metadata = None
    if metadata_dict:
        from ..models.upload_job import UploadMetadata, PrivacyStatus
        metadata = UploadMetadata(
            title=metadata_dict.get("title", ""),
            description=metadata_dict.get("description", ""),
            tags=metadata_dict.get("tags", []),
            privacy_status=PrivacyStatus(metadata_dict.get("privacy_status", "unlisted")),
            category_id=metadata_dict.get("category_id", "22"),
            playlist_id=metadata_dict.get("playlist_id"),
            notify_subscribers=metadata_dict.get("notify_subscribers", True),
            made_for_kids=metadata_dict.get("made_for_kids", False),
        )

    try:
        if package_id:
            job = service.enqueue(package_id, metadata)
        else:
            job = service.enqueue_latest(metadata)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {"status": "queued", "job": job.model_dump(mode="json")}


@router.get("/jobs", response_model=list[dict[str, Any]])
async def list_upload_jobs(
    service: UploadService = Depends(get_upload_service),
) -> list[dict[str, Any]]:
    """Return recent upload jobs."""
    return [j.model_dump(mode="json") for j in service.list_jobs()]


@router.get("/jobs/{job_id}", response_model=dict[str, Any])
async def get_upload_job(
    job_id: str,
    service: UploadService = Depends(get_upload_service),
) -> dict[str, Any]:
    """Return an upload job by id."""
    job = service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Upload job not found")
    return job.model_dump(mode="json")


@router.post("/jobs/{job_id}/run", response_model=dict[str, Any])
async def run_upload_job(
    job_id: str,
    service: UploadService = Depends(get_upload_service),
) -> dict[str, Any]:
    """Process a specific upload job (blocks until complete)."""
    try:
        job = service.process_job(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "status": job.status.value,
        "job_id": job.id,
        "error": job.error,
        "result": job.result.model_dump(mode="json") if job.result else None,
    }


@router.get("/records", response_model=list[dict[str, Any]])
async def list_upload_records(
    service: UploadService = Depends(get_upload_service),
) -> list[dict[str, Any]]:
    """Return recent upload records (history)."""
    return [r.model_dump(mode="json") for r in service.list_records()]


@router.get("/records/{record_id}", response_model=dict[str, Any])
async def get_upload_record(
    record_id: str,
    service: UploadService = Depends(get_upload_service),
) -> dict[str, Any]:
    """Return an upload record by id."""
    record = service.get_record(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return record.model_dump(mode="json")


@router.get("/records/job/{job_id}", response_model=dict[str, Any] | None)
async def get_upload_record_by_job(
    job_id: str,
    service: UploadService = Depends(get_upload_service),
) -> dict[str, Any] | None:
    """Return the upload record for a given job id."""
    record = service.get_record_by_job_id(job_id)
    if record is None:
        return None
    return record.model_dump(mode="json")