import pytest

from backend.services.finding_lifecycle import (
    get_finding,
    list_findings,
    register_scan_findings,
    update_finding_status,
)


@pytest.fixture
def sample_finding():
    return {
        "bucket_name": "sentinel-demo-bucket",
        "check": "s3_bucket_policy",
        "status": "WARNING",
        "severity": "HIGH",
        "message": "Wildcard principal detected",
        "risk_score": 90,
        "risk_level": "HIGH",
    }


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch, tmp_path):
    database_path = tmp_path / "test_lifecycle.db"

    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(database_path),
    )


def test_register_new_warning_finding(sample_finding):
    result = register_scan_findings(
        region="ap-south-1",
        source="mock_data",
        findings=[sample_finding],
    )

    assert result == {
        "registered": 1,
        "refreshed": 0,
        "reopened": 0,
    }

    findings = list_findings()

    assert len(findings) == 1
    assert findings[0]["status"] == "OPEN"


def test_pass_findings_are_not_registered(sample_finding):
    sample_finding["status"] = "PASS"

    result = register_scan_findings(
        region="ap-south-1",
        source="mock_data",
        findings=[sample_finding],
    )

    assert result["registered"] == 0
    assert list_findings() == []


def test_existing_status_is_preserved(sample_finding):
    register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    finding = list_findings()[0]

    update_finding_status(
        finding["id"],
        "ACKNOWLEDGED",
        "Reviewed by security analyst.",
    )

    result = register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    updated_finding = get_finding(finding["id"])

    assert result["refreshed"] == 1
    assert updated_finding["status"] == "ACKNOWLEDGED"


def test_finding_reopens_after_rediscovery(sample_finding):
    register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    finding = list_findings()[0]

    update_finding_status(
        finding["id"],
        "ACKNOWLEDGED",
    )

    update_finding_status(
        finding["id"],
        "IN_PROGRESS",
    )

    update_finding_status(
        finding["id"],
        "RESOLVED",
        "Issue fixed and verified.",
    )

    result = register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    updated_finding = get_finding(finding["id"])

    assert result["reopened"] == 1
    assert updated_finding["status"] == "OPEN"


def test_invalid_status_transition_is_rejected(sample_finding):
    register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    finding = list_findings()[0]

    with pytest.raises(ValueError):
        update_finding_status(
            finding["id"],
            "RESOLVED",
        )


def test_invalid_status_is_rejected(sample_finding):
    register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    finding = list_findings()[0]

    with pytest.raises(ValueError):
        update_finding_status(
            finding["id"],
            "INVALID",
        )


def test_missing_finding_returns_none():
    assert get_finding(999) is None


def test_audit_history_records_status_changes(sample_finding):
    register_scan_findings(
        "ap-south-1",
        "mock_data",
        [sample_finding],
    )

    finding = list_findings()[0]

    update_finding_status(
        finding["id"],
        "ACKNOWLEDGED",
        "Reviewed.",
    )

    update_finding_status(
        finding["id"],
        "IN_PROGRESS",
        "Remediation started.",
    )

    updated_finding = get_finding(finding["id"])

    assert len(updated_finding["events"]) == 3

    assert [
        event["new_status"]
        for event in updated_finding["events"]
    ] == [
        "OPEN",
        "ACKNOWLEDGED",
        "IN_PROGRESS",
    ]