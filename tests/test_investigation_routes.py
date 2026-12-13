
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.finding_lifecycle import register_scan_findings


client = TestClient(app)


@pytest.fixture
def api_setup(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "investigation_api.db"),
    )

    result = register_scan_findings(
        region="ap-south-1",
        source="mock_data",
        findings=[
            {
                "bucket_name": "api-test-bucket",
                "check": "s3_bucket_policy",
                "status": "WARNING",
                "severity": "HIGH",
                "message": "Test finding",
                "risk_score": 90,
                "risk_level": "HIGH",
            }
        ],
    )

    assert result["registered"] == 1

    return client


def create_test_investigation(api_setup):
    response = api_setup.post(
        "/investigations/findings/1",
        json={
            "title": "API Security Investigation",
            "objective": "Investigate the bucket policy warning.",
        },
    )

    assert response.status_code == 201

    return response.json()["investigation"]["id"]


def test_create_investigation(api_setup):
    response = api_setup.post(
        "/investigations/findings/1",
        json={
            "title": "Public Bucket Investigation",
            "objective": "Investigate public access.",
        },
    )

    assert response.status_code == 201

    data = response.json()["investigation"]

    assert data["finding_id"] == 1
    assert data["status"] == "OPEN"
    assert data["title"] == "Public Bucket Investigation"


def test_create_investigation_for_missing_finding(api_setup):
    response = api_setup.post(
        "/investigations/findings/999",
        json={
            "title": "Missing Finding Investigation",
        },
    )

    assert response.status_code == 404


def test_list_investigations(api_setup):
    create_test_investigation(api_setup)

    response = api_setup.get("/investigations/")

    assert response.status_code == 200
    assert len(response.json()["investigations"]) == 1


def test_filter_investigations_by_finding(api_setup):
    create_test_investigation(api_setup)

    response = api_setup.get(
        "/investigations/",
        params={"finding_id": 1},
    )

    assert response.status_code == 200
    assert len(response.json()["investigations"]) == 1


def test_get_investigation_detail(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.get(
        f"/investigations/{investigation_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == investigation_id
    assert data["finding_id"] == 1
    assert len(data["events"]) == 1


def test_get_missing_investigation(api_setup):
    response = api_setup.get("/investigations/999")

    assert response.status_code == 404


def test_update_investigation_status(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.patch(
        f"/investigations/{investigation_id}/status",
        json={
            "status": "IN_PROGRESS",
            "note": "Investigation started.",
        },
    )

    assert response.status_code == 200
    assert response.json()["investigation"]["status"] == "IN_PROGRESS"


def test_reject_invalid_status_transition(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.patch(
        f"/investigations/{investigation_id}/status",
        json={"status": "COMPLETED"},
    )

    assert response.status_code == 400


def test_add_investigation_note(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.post(
        f"/investigations/{investigation_id}/notes",
        json={
            "content": "Bucket policy permits public access.",
            "classification": "CONFIRMED_FACT",
        },
    )

    assert response.status_code == 201

    data = response.json()["investigation"]

    assert len(data["notes"]) == 1
    assert data["notes"][0]["classification"] == "CONFIRMED_FACT"


def test_reject_invalid_note_classification(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.post(
        f"/investigations/{investigation_id}/notes",
        json={
            "content": "Invalid classification test.",
            "classification": "UNKNOWN",
        },
    )

    assert response.status_code == 422


def test_add_investigation_evidence(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.post(
        f"/investigations/{investigation_id}/evidence",
        json={
            "title": "Mock bucket policy",
            "description": "Sample configuration from mock data.",
            "classification": "CONFIRMED_FACT",
            "source_type": "MOCK",
            "source_reference": "mock_data/s3_bucket_policy",
        },
    )

    assert response.status_code == 201

    data = response.json()["investigation"]

    assert len(data["evidence"]) == 1
    assert data["evidence"][0]["source_type"] == "MOCK"


def test_reject_invalid_evidence_source(api_setup):
    investigation_id = create_test_investigation(api_setup)

    response = api_setup.post(
        f"/investigations/{investigation_id}/evidence",
        json={
            "title": "Invalid evidence",
            "description": "Testing invalid source.",
            "classification": "HYPOTHESIS",
            "source_type": "UNKNOWN",
        },
    )

    assert response.status_code == 422


def test_add_note_to_missing_investigation(api_setup):
    response = api_setup.post(
        "/investigations/999/notes",
        json={
            "content": "Test note.",
            "classification": "HYPOTHESIS",
        },
    )

    assert response.status_code == 404


def test_add_evidence_to_missing_investigation(api_setup):
    response = api_setup.post(
        "/investigations/999/evidence",
        json={
            "title": "Test evidence",
            "description": "Test description.",
            "classification": "CONFIRMED_FACT",
            "source_type": "MOCK",
        },
    )

    assert response.status_code == 404
