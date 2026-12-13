
import pytest

from backend.services.finding_lifecycle import register_scan_findings
from backend.services.investigation import (
    add_investigation_evidence,
    add_investigation_note,
    create_investigation,
    get_investigation,
    initialize_investigation_tables,
    list_investigations,
    update_investigation_status,
)


@pytest.fixture
def setup_investigation_db(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "investigation_test.db"),
    )

    initialize_investigation_tables()

    result = register_scan_findings(
        region="ap-south-1",
        source="mock_data",
        findings=[
            {
                "bucket_name": "test-bucket",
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

    investigation = create_investigation(
        finding_id=1,
        title="Test Security Investigation",
        objective="Investigate the bucket policy warning.",
    )

    return investigation


def test_create_investigation(setup_investigation_db):
    investigation = setup_investigation_db

    assert investigation is not None
    assert investigation["finding_id"] == 1
    assert investigation["title"] == "Test Security Investigation"
    assert investigation["status"] == "OPEN"
    assert len(investigation["events"]) == 1
    assert investigation["events"][0]["event_type"] == "CREATED"


def test_create_investigation_for_missing_finding(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "missing_finding.db"),
    )

    result = create_investigation(
        finding_id=999,
        title="Invalid Investigation",
    )

    assert result is None


def test_list_investigations(setup_investigation_db):
    investigations = list_investigations()

    assert len(investigations) == 1
    assert investigations[0]["title"] == "Test Security Investigation"

    filtered = list_investigations(finding_id=1)

    assert len(filtered) == 1

    assert list_investigations(finding_id=999) == []


def test_add_confirmed_fact_note(setup_investigation_db):
    investigation_id = setup_investigation_db["id"]

    result = add_investigation_note(
        investigation_id=investigation_id,
        content="Bucket policy allows public access.",
        classification="CONFIRMED_FACT",
    )

    assert result is not None
    assert len(result["notes"]) == 1
    assert result["notes"][0]["classification"] == "CONFIRMED_FACT"
    assert result["events"][-1]["event_type"] == "NOTE_ADDED"


def test_add_hypothesis_note(setup_investigation_db):
    investigation_id = setup_investigation_db["id"]

    result = add_investigation_note(
        investigation_id=investigation_id,
        content="The policy may have been changed accidentally.",
        classification="HYPOTHESIS",
    )

    assert result["notes"][0]["classification"] == "HYPOTHESIS"


def test_reject_invalid_note_classification(setup_investigation_db):
    with pytest.raises(ValueError, match="Invalid note classification"):
        add_investigation_note(
            investigation_id=setup_investigation_db["id"],
            content="Invalid classification test.",
            classification="UNKNOWN",
        )


def test_add_mock_evidence(setup_investigation_db):
    investigation_id = setup_investigation_db["id"]

    result = add_investigation_evidence(
        investigation_id=investigation_id,
        title="Mock bucket policy",
        description="Sample policy configuration from mock data.",
        classification="CONFIRMED_FACT",
        source_type="MOCK",
        source_reference="mock_data/s3_bucket_policy",
    )

    assert result is not None
    assert len(result["evidence"]) == 1

    evidence = result["evidence"][0]

    assert evidence["title"] == "Mock bucket policy"
    assert evidence["source_type"] == "MOCK"
    assert evidence["classification"] == "CONFIRMED_FACT"

    assert result["events"][-1]["event_type"] == "EVIDENCE_ADDED"


def test_reject_invalid_evidence_source(setup_investigation_db):
    with pytest.raises(ValueError, match="Invalid evidence source type"):
        add_investigation_evidence(
            investigation_id=setup_investigation_db["id"],
            title="Invalid evidence",
            description="Testing invalid source.",
            classification="HYPOTHESIS",
            source_type="UNKNOWN",
        )


def test_update_investigation_status(setup_investigation_db):
    investigation_id = setup_investigation_db["id"]

    result = update_investigation_status(
        investigation_id=investigation_id,
        new_status="IN_PROGRESS",
        note="Investigation started.",
    )

    assert result["status"] == "IN_PROGRESS"
    assert result["events"][-1]["event_type"] == "STATUS_CHANGED"
    assert "Investigation started." in result["events"][-1]["description"]


def test_complete_investigation(setup_investigation_db):
    investigation_id = setup_investigation_db["id"]

    update_investigation_status(
        investigation_id,
        "IN_PROGRESS",
    )

    result = update_investigation_status(
        investigation_id,
        "COMPLETED",
    )

    assert result["status"] == "COMPLETED"


def test_reject_invalid_status_transition(setup_investigation_db):
    with pytest.raises(ValueError, match="not allowed"):
        update_investigation_status(
            investigation_id=setup_investigation_db["id"],
            new_status="COMPLETED",
        )


def test_reject_repeated_status(setup_investigation_db):
    with pytest.raises(ValueError, match="already has this status"):
        update_investigation_status(
            investigation_id=setup_investigation_db["id"],
            new_status="OPEN",
        )


def test_get_missing_investigation(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(tmp_path / "missing_investigation.db"),
    )

    assert get_investigation(999) is None


def test_missing_investigation_note(setup_investigation_db):
    result = add_investigation_note(
        investigation_id=999,
        content="Test note",
        classification="HYPOTHESIS",
    )

    assert result is None


def test_missing_investigation_evidence(setup_investigation_db):
    result = add_investigation_evidence(
        investigation_id=999,
        title="Test evidence",
        description="Test description",
        classification="CONFIRMED_FACT",
        source_type="MOCK",
    )

    assert result is None
