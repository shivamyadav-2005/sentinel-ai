from fastapi.testclient import TestClient

from backend.main import app
from backend.services.scan_history import save_scan


client = TestClient(app)


def make_finding(
    bucket_name,
    check,
    risk_score,
    risk_level="HIGH",
):
    return {
        "bucket_name": bucket_name,
        "check": check,
        "status": "WARNING",
        "severity": "HIGH",
        "message": f"Test finding: {check}",
        "risk_score": risk_score,
        "risk_level": risk_level,
    }


def save_test_scan(
    scan_name,
    findings,
    region="ap-south-1",
    source="mock_data",
):
    return save_scan(
        scan_name=scan_name,
        region=region,
        source=source,
        findings=findings,
    )


def test_compare_scans_identifies_new_resolved_and_unchanged_findings(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "comparison.db"),
    )

    older_id = save_test_scan(
        "Older Scan",
        [
            make_finding(
                "bucket-a",
                "s3_bucket_policy",
                90,
            ),
            make_finding(
                "bucket-b",
                "s3_public_access_block",
                20,
            ),
        ],
    )

    newer_id = save_test_scan(
        "Newer Scan",
        [
            make_finding(
                "bucket-a",
                "s3_bucket_policy",
                70,
            ),
            make_finding(
                "bucket-c",
                "s3_bucket_policy",
                50,
            ),
        ],
    )

    response = client.get(
        "/scans/history/compare",
        params={
            "older_scan_id": older_id,
            "newer_scan_id": newer_id,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["summary"] == {
        "new_findings": 1,
        "resolved_findings": 1,
        "unchanged_findings": 1,
        "risk_changes": 1,
    }

    assert data["new_findings"][0]["bucket_name"] == "bucket-c"
    assert data["resolved_findings"][0]["bucket_name"] == "bucket-b"

    unchanged = data["unchanged_findings"][0]

    assert unchanged["identity"]["bucket_name"] == "bucket-a"
    assert unchanged["older_risk_score"] == 90
    assert unchanged["newer_risk_score"] == 70
    assert unchanged["risk_score_delta"] == -20

    assert data["risk_changes"][0]["risk_score_delta"] == -20


def test_compare_scans_calculates_aggregate_risk_change(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "comparison.db"),
    )

    older_id = save_test_scan(
        "Older Scan",
        [
            make_finding("bucket-a", "check-a", 90),
            make_finding("bucket-b", "check-b", 20),
        ],
    )

    newer_id = save_test_scan(
        "Newer Scan",
        [
            make_finding("bucket-a", "check-a", 70),
            make_finding("bucket-c", "check-c", 50),
        ],
    )

    response = client.get(
        "/scans/history/compare",
        params={
            "older_scan_id": older_id,
            "newer_scan_id": newer_id,
        },
    )

    assert response.status_code == 200

    aggregate = response.json()["aggregate_risk"]

    assert aggregate["older_total_score"] == 110
    assert aggregate["newer_total_score"] == 120
    assert aggregate["score_delta"] == 10
    assert aggregate["trend"] == "increased"


def test_compare_scans_rejects_same_scan(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "comparison.db"),
    )

    scan_id = save_test_scan(
        "Single Scan",
        [],
    )

    response = client.get(
        "/scans/history/compare",
        params={
            "older_scan_id": scan_id,
            "newer_scan_id": scan_id,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot compare a scan with itself"
    )


def test_compare_scans_returns_404_for_missing_scan(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "comparison.db"),
    )

    response = client.get(
        "/scans/history/compare",
        params={
            "older_scan_id": 1,
            "newer_scan_id": 999,
        },
    )

    assert response.status_code == 404


def test_compare_scans_rejects_different_regions(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "comparison.db"),
    )

    older_id = save_test_scan(
        "Mumbai Region Scan",
        [],
        region="ap-south-1",
    )

    newer_id = save_test_scan(
        "Singapore Region Scan",
        [],
        region="ap-southeast-1",
    )

    response = client.get(
        "/scans/history/compare",
        params={
            "older_scan_id": older_id,
            "newer_scan_id": newer_id,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot compare scans from different regions"
    )