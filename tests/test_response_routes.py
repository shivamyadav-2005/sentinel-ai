
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.finding_lifecycle import register_scan_findings
from backend.services.response_playbooks import initialize_response_tables


client = TestClient(app)


@pytest.fixture
def response_api_setup(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "response_api_test.db"),
    )

    initialize_response_tables()

    result = register_scan_findings(
        region="ap-south-1",
        source="mock_data",
        findings=[
            {
                "bucket_name": "response-api-test-bucket",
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

    investigation_response = client.post(
        "/investigations/findings/1",
        json={
            "title": "Response API Investigation",
            "objective": "Investigate wildcard bucket access.",
        },
    )

    assert investigation_response.status_code == 201

    investigation_id = (
        investigation_response.json()["investigation"]["id"]
    )

    return {
        "client": client,
        "investigation_id": investigation_id,
    }


def create_test_response_plan(response_api_setup):
    api_client = response_api_setup["client"]
    investigation_id = response_api_setup["investigation_id"]

    response = api_client.post(
        f"/response/investigations/{investigation_id}/plans",
        json={
            "title": "Test Response API Plan",
        },
    )

    assert response.status_code == 201

    return response.json()


def test_create_response_plan_through_api(response_api_setup):
    plan = create_test_response_plan(response_api_setup)

    assert plan["investigation_id"] == response_api_setup["investigation_id"]
    assert plan["title"] == "Test Response API Plan"
    assert plan["status"] == "OPEN"

    assert len(plan["actions"]) == 4
    assert len(plan["events"]) == 5

    assert all(
        action["status"] == "PENDING_APPROVAL"
        for action in plan["actions"]
    )


def test_create_response_plan_for_missing_investigation(
    response_api_setup,
):
    response = response_api_setup["client"].post(
        "/response/investigations/999/plans",
        json={
            "title": "Missing Investigation Plan",
        },
    )

    assert response.status_code == 404


def test_create_response_plan_rejects_invalid_title(
    response_api_setup,
):
    response = response_api_setup["client"].post(
        "/response/investigations/1/plans",
        json={
            "title": "AB",
        },
    )

    assert response.status_code == 422


def test_list_response_plans(response_api_setup):
    api_client = response_api_setup["client"]

    create_test_response_plan(response_api_setup)

    response = api_client.get("/response/plans")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_filter_response_plans_by_investigation(
    response_api_setup,
):
    api_client = response_api_setup["client"]
    investigation_id = response_api_setup["investigation_id"]

    create_test_response_plan(response_api_setup)

    response = api_client.get(
        "/response/plans",
        params={"investigation_id": investigation_id},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_response_plan_details(response_api_setup):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    response = api_client.get(
        f"/response/plans/{plan['id']}",
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == plan["id"]
    assert len(data["actions"]) == 4
    assert len(data["events"]) == 5


def test_get_missing_response_plan(response_api_setup):
    response = response_api_setup["client"].get(
        "/response/plans/999",
    )

    assert response.status_code == 404


def test_approve_response_action_through_api(response_api_setup):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    action_id = plan["actions"][0]["id"]

    response = api_client.post(
        f"/response/actions/{action_id}/approve",
        json={
            "reviewer": "API Test Reviewer",
            "note": "Approved for local simulation testing.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    action = next(
        item for item in data["actions"]
        if item["id"] == action_id
    )

    assert action["status"] == "APPROVED"
    assert action["reviewer"] == "API Test Reviewer"

    assert data["events"][-1]["event_type"] == "ACTION_APPROVED"


def test_reject_response_action_through_api(response_api_setup):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    action_id = plan["actions"][0]["id"]

    response = api_client.post(
        f"/response/actions/{action_id}/reject",
        json={
            "reviewer": "API Test Reviewer",
            "reason": "Rejected during API testing.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    action = next(
        item for item in data["actions"]
        if item["id"] == action_id
    )

    assert action["status"] == "REJECTED"
    assert action["reviewer"] == "API Test Reviewer"
    assert action["review_note"] == "Rejected during API testing."

    assert data["events"][-1]["event_type"] == "ACTION_REJECTED"


def test_simulate_approved_action_through_api(response_api_setup):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    action_id = plan["actions"][0]["id"]

    approval = api_client.post(
        f"/response/actions/{action_id}/approve",
        json={
            "reviewer": "API Test Reviewer",
            "note": "Approved for simulation.",
        },
    )

    assert approval.status_code == 200

    response = api_client.post(
        f"/response/actions/{action_id}/simulate",
        json={
            "confirmed": True,
            "note": "Testing local simulation.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    action = next(
        item for item in data["actions"]
        if item["id"] == action_id
    )

    assert action["status"] == "SIMULATED"
    assert "SIMULATION ONLY" in action["simulation_result"]
    assert "No AWS API calls were made" in action["simulation_result"]

    assert data["events"][-1]["event_type"] == "ACTION_SIMULATED"


def test_cannot_simulate_pending_action_through_api(
    response_api_setup,
):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    action_id = plan["actions"][0]["id"]

    response = api_client.post(
        f"/response/actions/{action_id}/simulate",
        json={
            "confirmed": True,
            "note": "Testing pending-action protection.",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only approved actions can be simulated"
    )


def test_cannot_simulate_rejected_action_through_api(
    response_api_setup,
):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    action_id = plan["actions"][0]["id"]

    rejection = api_client.post(
        f"/response/actions/{action_id}/reject",
        json={
            "reviewer": "API Test Reviewer",
            "reason": "Rejected for security testing.",
        },
    )

    assert rejection.status_code == 200

    response = api_client.post(
        f"/response/actions/{action_id}/simulate",
        json={
            "confirmed": True,
            "note": "Testing rejected-action protection.",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only approved actions can be simulated"
    )


def test_simulation_requires_explicit_confirmation(
    response_api_setup,
):
    api_client = response_api_setup["client"]
    plan = create_test_response_plan(response_api_setup)

    action_id = plan["actions"][0]["id"]

    api_client.post(
        f"/response/actions/{action_id}/approve",
        json={
            "reviewer": "API Test Reviewer",
        },
    )

    response = api_client.post(
        f"/response/actions/{action_id}/simulate",
        json={
            "confirmed": False,
        },
    )

    assert response.status_code == 422


def test_approve_missing_action_returns_404(response_api_setup):
    response = response_api_setup["client"].post(
        "/response/actions/999/approve",
        json={
            "reviewer": "API Test Reviewer",
        },
    )

    assert response.status_code == 404


def test_reject_missing_action_returns_404(response_api_setup):
    response = response_api_setup["client"].post(
        "/response/actions/999/reject",
        json={
            "reviewer": "API Test Reviewer",
            "reason": "Missing action test.",
        },
    )

    assert response.status_code == 404


def test_simulate_missing_action_returns_404(response_api_setup):
    response = response_api_setup["client"].post(
        "/response/actions/999/simulate",
        json={
            "confirmed": True,
        },
    )

    assert response.status_code == 404
