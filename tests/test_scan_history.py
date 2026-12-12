from fastapi.testclient import TestClient

from backend.main import app
from backend.services.scan_history import (
    get_scan,
    list_scans,
    save_scan,
)


client = TestClient(app)


def sample_findings():
    return [
        {
            "bucket_name": "test-bucket",
            "check": "s3_bucket_policy",
            "status": "WARNING",
            "severity": "HIGH",
            "message": "Test finding",
            "risk_score": 90,
            "risk_level": "HIGH",
        }
    ]


def test_save_scan_returns_database_id(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    scan_id = save_scan(
        scan_name="Unit Test Scan",
        region="ap-south-1",
        source="mock_data",
        findings=sample_findings(),
    )

    assert scan_id == 1


def test_list_scans_returns_saved_scans_newest_first(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    first_id = save_scan(
        scan_name="First Scan",
        region="ap-south-1",
        source="mock_data",
        findings=sample_findings(),
    )

    second_id = save_scan(
        scan_name="Second Scan",
        region="ap-south-1",
        source="mock_data",
        findings=sample_findings(),
    )

    scans = list_scans()

    assert first_id == 1
    assert second_id == 2
    assert len(scans) == 2
    assert scans[0]["id"] == second_id
    assert scans[0]["scan_name"] == "Second Scan"
    assert scans[1]["id"] == first_id
    assert scans[1]["scan_name"] == "First Scan"


def test_get_scan_returns_complete_scan(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    findings = sample_findings()

    scan_id = save_scan(
        scan_name="Detailed Scan",
        region="ap-south-1",
        source="mock_data",
        findings=findings,
    )

    scan = get_scan(scan_id)

    assert scan is not None
    assert scan["id"] == scan_id
    assert scan["scan_name"] == "Detailed Scan"
    assert scan["region"] == "ap-south-1"
    assert scan["source"] == "mock_data"
    assert scan["finding_count"] == 1
    assert scan["findings"] == findings


def test_get_scan_returns_none_for_missing_id(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    scan = get_scan(999)

    assert scan is None


def test_scan_history_endpoint_returns_saved_scans(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    response = client.post(
        "/scans/",
        json={
            "region": "ap-south-1",
            "scan_name": "History API Test",
        },
    )

    assert response.status_code == 200

    history_response = client.get("/scans/history/")

    assert history_response.status_code == 200

    data = history_response.json()

    assert data["total"] == 1
    assert len(data["scans"]) == 1
    assert data["scans"][0]["scan_name"] == "History API Test"
    assert data["scans"][0]["finding_count"] == 2


def test_scan_history_detail_endpoint_returns_scan(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    client.post(
        "/scans/",
        json={
            "region": "ap-south-1",
            "scan_name": "Detail API Test",
        },
    )

    response = client.get("/scans/history/1")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 1
    assert data["scan_name"] == "Detail API Test"
    assert data["finding_count"] == 2
    assert len(data["findings"]) == 2


def test_scan_history_detail_endpoint_returns_404_for_missing_scan(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "test.db"),
    )

    response = client.get("/scans/history/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Scan history record not found"