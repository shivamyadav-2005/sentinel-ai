
from fastapi import APIRouter, HTTPException, status

from backend.response_schemas import (
    ResponseApproval,
    ResponsePlanCreate,
    ResponseRejection,
    ResponseSimulationRequest,
)
from backend.services.response_playbooks import (
    approve_response_action,
    create_response_plan,
    get_response_plan,
    list_response_plans,
    reject_response_action,
    simulate_response_action,
)

router = APIRouter(
    prefix="/response",
    tags=["Response Playbooks"],
)


@router.get("/plans")
def get_response_plans(investigation_id: int | None = None):
    """List response plans, optionally filtered by investigation."""
    return list_response_plans(investigation_id=investigation_id)


@router.post(
    "/investigations/{investigation_id}/plans",
    status_code=status.HTTP_201_CREATED,
)
def create_plan(investigation_id: int, payload: ResponsePlanCreate):
    """Create a response plan for an existing investigation."""
    try:
        result = create_response_plan(
            investigation_id=investigation_id,
            title=payload.title,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation or associated finding not found.",
        )

    return result


@router.get("/plans/{plan_id}")
def get_plan(plan_id: int):
    """Retrieve a response plan with its actions and audit events."""
    result = get_response_plan(plan_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Response plan not found.",
        )

    return result


@router.post("/actions/{action_id}/approve")
def approve_action(action_id: int, payload: ResponseApproval):
    """Approve a pending response action. This does not execute it."""
    try:
        result = approve_response_action(
            action_id=action_id,
            reviewer=payload.reviewer,
            note=payload.note,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Response action not found.",
        )

    return result


@router.post("/actions/{action_id}/reject")
def reject_action(action_id: int, payload: ResponseRejection):
    """Reject a pending response action."""
    try:
        result = reject_response_action(
            action_id=action_id,
            reviewer=payload.reviewer,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Response action not found.",
        )

    return result


@router.post("/actions/{action_id}/simulate")
def simulate_action(
    action_id: int,
    payload: ResponseSimulationRequest,
):
    """
    Simulate an approved action locally.

    This endpoint never makes AWS API calls or changes cloud resources.
    """
    try:
        result = simulate_response_action(
            action_id=action_id,
            note=payload.note,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Response action not found.",
        )

    return result
