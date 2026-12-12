import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    database_path = tmp_path / "finding_routes.db"

    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(database_path),
    )

    return TestClient(app)


@pytest.fixture
def seeded_finding(client):
    response = client.post(
        "/scans/",
        json={
            "region": "ap-south-1",
            "scan_name": "Lifecycle API Test",
        },
    )

    assert response.status_code == 200

    findings_response = client.get("/findings/")

    assert findings_response.status_code == 200

    findings = findings_response.json()["findings"]

    assert len(findings) == 1

    return findings[0]


def test_list_findings(client, seeded_finding):
    response = client.get("/findings/")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["findings"][0]["status"] == "OPEN"


def test_filter_findings_by_status(client, seeded_finding):
    response = client.get("/findings/?status=OPEN")

    assert response.status_code == 200
    assert response.json()["total"] == 1

    response = client.get("/findings/?status=RESOLVED")

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_invalid_status_filter(client):
    response = client.get("/findings/?status=INVALID")

    assert response.status_code == 422


def test_get_finding_detail(client, seeded_finding):
    finding_id = seeded_finding["id"]

    response = client.get(f"/findings/{finding_id}")

    assert response.status_code == 200
    assert response.json()["id"] == finding_id
    assert response.json()["status"] == "OPEN"
    assert len(response.json()["events"]) == 1


def test_update_finding_status(client, seeded_finding):
    finding_id = seeded_finding["id"]

    response = client.patch(
        f"/findings/{finding_id}/status",
        json={
            "status": "ACKNOWLEDGED",
            "note": "Reviewed by security analyst.",
        },
    )

    assert response.status_code == 200

    finding = response.json()["finding"]

    assert finding["status"] == "ACKNOWLEDGED"
    assert finding["remediation_notes"] == (
        "Reviewed by security analyst."
    )
    assert len(finding["events"]) == 2


def test_invalid_status_transition_returns_400(
    client,
    seeded_finding,
):
    finding_id = seeded_finding["id"]

    response = client.patch(
        f"/findings/{finding_id}/status",
        json={
            "status": "RESOLVED",
            "note": "Trying to skip required steps.",
        },
    )

    assert response.status_code == 400


def test_missing_finding_returns_404(client):
    response = client.get("/findings/999")

    assert response.status_code == 404


def test_updating_missing_finding_returns_404(client):
    response = client.patch(
        "/findings/999/status",
        json={
            "status": "ACKNOWLEDGED",
            "note": "Test missing record.",
        },
    )

    assert response.status_code == 404