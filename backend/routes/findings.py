from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from backend.finding_schemas import FindingStatusUpdate
from backend.services.finding_lifecycle import (
    get_finding,
    list_findings,
    update_finding_status,
)


router = APIRouter(
    prefix="/findings",
    tags=["Finding Lifecycle"],
)


FindingStatus = Literal[
    "OPEN",
    "ACKNOWLEDGED",
    "IN_PROGRESS",
    "RESOLVED",
]


@router.get("/")
def get_findings(
    status: FindingStatus | None = Query(default=None),
):
    """List tracked security findings."""

    try:
        findings = list_findings(status=status)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return {
        "total": len(findings),
        "findings": findings,
    }


@router.get("/{finding_id}")
def get_finding_detail(finding_id: int):
    """Retrieve one finding and its audit history."""

    finding = get_finding(finding_id)

    if finding is None:
        raise HTTPException(
            status_code=404,
            detail="Finding not found",
        )

    return finding


@router.patch("/{finding_id}/status")
def change_finding_status(
    finding_id: int,
    request: FindingStatusUpdate,
):
    """Update finding status and record its audit event."""

    try:
        finding = update_finding_status(
            finding_id=finding_id,
            new_status=request.status,
            note=request.note,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if finding is None:
        raise HTTPException(
            status_code=404,
            detail="Finding not found",
        )

    return {
        "message": "Finding updated successfully",
        "finding": finding,
    }