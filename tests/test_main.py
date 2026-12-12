from fastapi import Request
from fastapi.testclient import TestClient

from backend.errors import resource_not_found
from backend.main import app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "SentinelAI API is running!",
        "status": "online",
        "environment": "development",
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "SentinelAI",
    }


def test_resource_not_found_error():
    error = resource_not_found("Conversation not found")

    assert error.status_code == 404
    assert error.detail == "Conversation not found"


def test_api_error_handler():
    async def trigger_api_error(request: Request):
        raise resource_not_found("Conversation not found")

    app.add_api_route(
        "/_test-api-error",
        trigger_api_error,
        methods=["GET"],
    )

    try:
        response = client.get("/_test-api-error")

        assert response.status_code == 404
        assert response.json() == {
            "error": {
                "message": "Conversation not found",
                "status_code": 404,
            }
        }
    finally:
        app.router.routes[:] = [
            route
            for route in app.router.routes
            if getattr(route, "path", None) != "/_test-api-error"
        ]


def test_create_scan_accepts_valid_request(
    monkeypatch,
    tmp_path,
):
    test_database = tmp_path / "test_scans.db"
    monkeypatch.setenv(
        "SENTINELAI_DB_PATH",
        str(test_database),
    )

    response = client.post(
        "/scans/",
        json={
            "region": "ap-south-1",
            "scan_name": "Security Audit",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Scan analysis completed using mock data"
    assert data["scan"] == {
        "region": "ap-south-1",
        "scan_name": "Security Audit",
    }
    assert data["source"] == "mock_data"
    assert len(data["findings"]) == 2

    # Highest-risk finding must appear first.
    assert data["findings"][0]["status"] == "WARNING"
    assert data["findings"][0]["risk_score"] == 90
    assert data["findings"][0]["risk_level"] == "HIGH"

    # The passing finding must appear after the warning.
    assert data["findings"][1]["status"] == "PASS"
    assert data["findings"][1]["risk_score"] == 0
    assert data["findings"][1]["risk_level"] == "INFO"

    # Every finding must include risk information.
    for finding in data["findings"]:
        assert 0 <= finding["risk_score"] <= 100
        assert finding["risk_level"] in [
            "HIGH",
            "MEDIUM",
            "LOW",
            "INFO",
        ]
        assert finding["risk_explanation"].strip()

    # Confirm that the completed scan was persisted.
    history_response = client.get("/scans/history/")

    assert history_response.status_code == 200

    history_data = history_response.json()

    assert history_data["total"] == 1
    assert history_data["scans"][0]["scan_name"] == "Security Audit"
    assert history_data["scans"][0]["source"] == "mock_data"
    assert history_data["scans"][0]["finding_count"] == 2


def test_create_scan_rejects_empty_region():
    response = client.post(
        "/scans/",
        json={
            "region": "",
            "scan_name": "Security Audit",
        },
    )

    assert response.status_code == 422


def test_create_scan_rejects_missing_region():
    response = client.post(
        "/scans/",
        json={"scan_name": "Security Audit"},
    )

    assert response.status_code == 422


def test_create_scan_rejects_missing_scan_name():
    response = client.post(
        "/scans/",
        json={"region": "ap-south-1"},
    )

    assert response.status_code == 422


def test_create_scan_rejects_empty_scan_name():
    response = client.post(
        "/scans/",
        json={
            "region": "ap-south-1",
            "scan_name": "",
        },
    )

    assert response.status_code == 422


def test_create_scan_rejects_whitespace_only_fields():
    response = client.post(
        "/scans/",
        json={
            "region": "   ",
            "scan_name": "   ",
        },
    )

    assert response.status_code == 422


def test_create_scan_rejects_invalid_region_format():
    response = client.post(
        "/scans/",
        json={
            "region": "invalid-region",
            "scan_name": "Security Audit",
        },
    )

    assert response.status_code == 422


def test_create_scan_rejects_non_object_json():
    response = client.post(
        "/scans/",
        json=["ap-south-1", "Security Audit"],
    )

    assert response.status_code == 422


def test_create_scan_rejects_invalid_json_body():
    response = client.post(
        "/scans/",
        content="{invalid json",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422