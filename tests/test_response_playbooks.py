
import pytest

from backend.services.finding_lifecycle import register_scan_findings
from backend.services.investigation import create_investigation
from backend.services.response_playbooks import (
    approve_response_action,
    create_response_plan,
    get_response_plan,
    initialize_response_tables,
    reject_response_action,
    simulate_response_action,
)


@pytest.fixture
def setup_response_db(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "response_test.db"),
    )

    initialize_response_tables()

    result = register_scan_findings(
        region="ap-south-1",
        source="mock_data",
        findings=[
            {
                "bucket_name": "test-bucket",
                "check": "s3_bucket_policy",
                "status": "WARNING",
                "severity": "HIGH",
                "message": "Wildcard principal detected.",
                "risk_score": 90,
                "risk_level": "HIGH",
            }
        ],
    )

    assert result["registered"] == 1

    investigation = create_investigation(
        finding_id=1,
        title="Test Security Investigation",
        objective="Investigate wildcard bucket access.",
    )

    assert investigation is not None

    plan = create_response_plan(
        investigation_id=investigation["id"],
        title="Test S3 Response Plan",
    )

    assert plan is not None

    return plan


def test_create_response_plan(setup_response_db):
    plan = setup_response_db

    assert plan["title"] == "Test S3 Response Plan"
    assert plan["status"] == "OPEN"
    assert plan["investigation_id"] == 1

    assert len(plan["actions"]) == 4
    assert len(plan["events"]) == 5

    assert all(
        action["status"] == "PENDING_APPROVAL"
        for action in plan["actions"]
    )

    assert plan["events"][0]["event_type"] == "PLAN_CREATED"


def test_response_plan_has_policy_recommendations(
    setup_response_db,
):
    plan = setup_response_db

    action_keys = {
        action["action_key"]
        for action in plan["actions"]
    }

    assert "REVIEW_POLICY" in action_keys
    assert "ASSESS_EFFECTIVE_ACCESS" in action_keys
    assert "RECOMMEND_POLICY_RESTRICTION" in action_keys
    assert "VALIDATE_POLICY" in action_keys


def test_create_response_plan_for_missing_investigation(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "missing_investigation.db"),
    )

    result = create_response_plan(
        investigation_id=999,
        title="Invalid Response Plan",
    )

    assert result is None


def test_approve_pending_action(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    result = approve_response_action(
        action_id=action_id,
        reviewer="Test Analyst",
        note="Reviewed and approved for simulation.",
    )

    assert result is not None

    action = next(
        item for item in result["actions"]
        if item["id"] == action_id
    )

    assert action["status"] == "APPROVED"
    assert action["reviewer"] == "Test Analyst"

    assert result["events"][-1]["event_type"] == "ACTION_APPROVED"


def test_reject_pending_action(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    result = reject_response_action(
        action_id=action_id,
        reviewer="Test Analyst",
        reason="This action requires additional review.",
    )

    assert result is not None

    action = next(
        item for item in result["actions"]
        if item["id"] == action_id
    )

    assert action["status"] == "REJECTED"
    assert action["review_note"] == (
        "This action requires additional review."
    )

    assert result["events"][-1]["event_type"] == "ACTION_REJECTED"


def test_cannot_approve_rejected_action(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    reject_response_action(
        action_id=action_id,
        reviewer="Test Analyst",
        reason="Rejected for testing.",
    )

    with pytest.raises(
        ValueError,
        match="Only pending actions can be approved",
    ):
        approve_response_action(
            action_id=action_id,
            reviewer="Test Analyst",
        )


def test_cannot_simulate_pending_action(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    with pytest.raises(
        ValueError,
        match="Only approved actions can be simulated",
    ):
        simulate_response_action(action_id=action_id)


def test_simulate_approved_action(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    approve_response_action(
        action_id=action_id,
        reviewer="Test Analyst",
    )

    result = simulate_response_action(
        action_id=action_id,
        note="Local test simulation.",
    )

    assert result is not None

    action = next(
        item for item in result["actions"]
        if item["id"] == action_id
    )

    assert action["status"] == "SIMULATED"
    assert "SIMULATION ONLY" in action["simulation_result"]
    assert "No AWS API calls were made" in action["simulation_result"]

    assert result["events"][-1]["event_type"] == "ACTION_SIMULATED"


def test_simulation_does_not_complete_plan_early(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    approve_response_action(
        action_id=action_id,
        reviewer="Test Analyst",
    )

    result = simulate_response_action(action_id=action_id)

    assert result["status"] == "OPEN"


def test_plan_completes_after_all_actions_are_simulated(
    setup_response_db,
):
    plan = setup_response_db

    for action in plan["actions"]:
        approve_response_action(
            action_id=action["id"],
            reviewer="Test Analyst",
        )

        result = simulate_response_action(
            action_id=action["id"],
        )

    assert result["status"] == "COMPLETED"

    assert all(
        action["status"] == "SIMULATED"
        for action in result["actions"]
    )


def test_plan_becomes_partially_completed_with_mixed_outcomes(
    setup_response_db,
):
    plan = setup_response_db
    actions = plan["actions"]

    # First action: approve and simulate.
    approve_response_action(
        action_id=actions[0]["id"],
        reviewer="Test Analyst",
    )
    simulate_response_action(actions[0]["id"])

    # Second action: reject.
    reject_response_action(
        action_id=actions[1]["id"],
        reviewer="Test Analyst",
        reason="Not required.",
    )

    # Third action: approve and simulate.
    approve_response_action(
        action_id=actions[2]["id"],
        reviewer="Test Analyst",
    )
    simulate_response_action(actions[2]["id"])

    # Fourth action: reject.
    result = reject_response_action(
        action_id=actions[3]["id"],
        reviewer="Test Analyst",
        reason="Rejected after review.",
    )

    assert result is not None
    assert result["status"] == "PARTIALLY_COMPLETED"

    statuses = [action["status"] for action in result["actions"]]

    assert statuses.count("SIMULATED") == 2
    assert statuses.count("REJECTED") == 2

    assert result["events"][-1]["event_type"] == "PLAN_STATUS_CHANGED"


def test_plan_becomes_rejected_when_all_actions_are_rejected(
    setup_response_db,
):
    plan = setup_response_db

    for action in plan["actions"]:
        result = reject_response_action(
            action_id=action["id"],
            reviewer="Test Analyst",
            reason="Rejected during testing.",
        )

    assert result is not None
    assert result["status"] == "REJECTED"

    assert all(
        action["status"] == "REJECTED"
        for action in result["actions"]
    )

    assert result["events"][-1]["event_type"] == "PLAN_STATUS_CHANGED"


def test_rejected_action_does_not_close_plan_with_unresolved_actions(
    setup_response_db,
):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    result = reject_response_action(
        action_id=action_id,
        reviewer="Test Analyst",
        reason="Rejected during testing.",
    )

    assert result is not None
    assert result["status"] == "OPEN"

    assert sum(
        action["status"] == "PENDING_APPROVAL"
        for action in result["actions"]
    ) == 3


def test_missing_action_returns_none(setup_response_db):
    assert approve_response_action(
        action_id=999,
        reviewer="Test Analyst",
    ) is None

    assert reject_response_action(
        action_id=999,
        reviewer="Test Analyst",
        reason="Not found.",
    ) is None

    assert simulate_response_action(
        action_id=999,
    ) is None


def test_reject_requires_reason(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    with pytest.raises(
        ValueError,
        match="Rejection reason is required",
    ):
        reject_response_action(
            action_id=action_id,
            reviewer="Test Analyst",
            reason="   ",
        )


def test_approve_requires_reviewer(setup_response_db):
    plan = setup_response_db
    action_id = plan["actions"][0]["id"]

    with pytest.raises(
        ValueError,
        match="Reviewer is required",
    ):
        approve_response_action(
            action_id=action_id,
            reviewer="   ",
        )


def test_get_missing_response_plan(setup_response_db):
    assert get_response_plan(999) is None
