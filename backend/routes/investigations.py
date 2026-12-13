
from fastapi import APIRouter, HTTPException, Query

from backend.investigation_schemas import (
    InvestigationCreate,
    InvestigationStatusUpdate,
    InvestigationNoteCreate,
    InvestigationEvidenceCreate,
)
from backend.services.investigation import (
    add_investigation_evidence,
    add_investigation_note,
    create_investigation,
    get_investigation,
    list_investigations,
    update_investigation_status,
)


router = APIRouter(
    prefix="/investigations",
    tags=["Security Investigations"],
)


@router.get("/")
def get_investigations(
    finding_id: int | None = Query(default=None, ge=1),
):
    """List investigations, optionally filtered by finding."""

    return {
        "investigations": list_investigations(
            finding_id=finding_id,
        )
    }


@router.post("/findings/{finding_id}", status_code=201)
def create_finding_investigation(
    finding_id: int,
    request: InvestigationCreate,
):
    """Create an investigation linked to a security finding."""

    if finding_id < 1:
        raise HTTPException(
            status_code=400,
            detail="Invalid finding ID",
        )

    try:
        investigation = create_investigation(
            finding_id=finding_id,
            title=request.title,
            objective=request.objective,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Finding not found",
        )

    return {
        "message": "Investigation created successfully",
        "investigation": investigation,
    }


@router.get("/{investigation_id}")
def get_investigation_detail(investigation_id: int):
    """Retrieve an investigation with its evidence, notes and timeline."""

    investigation = get_investigation(investigation_id)

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found",
        )

    return investigation


@router.patch("/{investigation_id}/status")
def change_investigation_status(
    investigation_id: int,
    request: InvestigationStatusUpdate,
):
    """Update investigation status."""

    try:
        investigation = update_investigation_status(
            investigation_id=investigation_id,
            new_status=request.status,
            note=request.note,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found",
        )

    return {
        "message": "Investigation status updated successfully",
        "investigation": investigation,
    }


@router.post("/{investigation_id}/notes", status_code=201)
def create_investigation_note(
    investigation_id: int,
    request: InvestigationNoteCreate,
):
    """Add a classified analyst note."""

    try:
        investigation = add_investigation_note(
            investigation_id=investigation_id,
            content=request.content,
            classification=request.classification,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found",
        )

    return {
        "message": "Investigation note added successfully",
        "investigation": investigation,
    }


@router.post("/{investigation_id}/evidence", status_code=201)
def create_investigation_evidence(
    investigation_id: int,
    request: InvestigationEvidenceCreate,
):
    """Add classified evidence to an investigation."""

    try:
        investigation = add_investigation_evidence(
            investigation_id=investigation_id,
            title=request.title,
            description=request.description,
            classification=request.classification,
            source_type=request.source_type,
            source_reference=request.source_reference,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found",
        )

    return {
        "message": "Investigation evidence added successfully",
        "investigation": investigation,
    }
