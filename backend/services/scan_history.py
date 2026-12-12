
import json
import os
import sqlite3

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_DATABASE_PATH = (
    PROJECT_ROOT / "data" / "sentinelai.db"
)


def get_database_path() -> Path:
    """Return the configured SQLite database path."""

    configured_path = os.getenv("SENTINELAI_DB_PATH")

    if configured_path:
        return Path(configured_path).expanduser().resolve()

    return DEFAULT_DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    """Create a SQLite connection and initialize its parent directory."""

    database_path = get_database_path()
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database() -> None:
    """Create the scan history table if it does not exist."""

    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_name TEXT NOT NULL,
                region TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL,
                findings_json TEXT NOT NULL
            )
            """
        )


def save_scan(
    scan_name: str,
    region: str,
    source: str,
    findings: list[dict[str, Any]],
) -> int:
    """Save a completed scan and return its database ID."""

    initialize_database()

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    findings_json = json.dumps(
        findings,
        ensure_ascii=False,
    )

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO scans (
                scan_name,
                region,
                source,
                created_at,
                findings_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                scan_name,
                region,
                source,
                created_at,
                findings_json,
            ),
        )

        return int(cursor.lastrowid)


def list_scans() -> list[dict[str, Any]]:
    """Return scan history, newest first."""

    initialize_database()

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                scan_name,
                region,
                source,
                created_at,
                findings_json
            FROM scans
            ORDER BY id DESC
            """
        ).fetchall()

    scans = []

    for row in rows:
        findings = json.loads(row["findings_json"])

        scans.append(
            {
                "id": row["id"],
                "scan_name": row["scan_name"],
                "region": row["region"],
                "source": row["source"],
                "created_at": row["created_at"],
                "finding_count": len(findings),
                "findings": findings,
            }
        )

    return scans


def get_scan(scan_id: int) -> dict[str, Any] | None:
    """Retrieve one historical scan by its ID."""

    initialize_database()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                id,
                scan_name,
                region,
                source,
                created_at,
                findings_json
            FROM scans
            WHERE id = ?
            """,
            (scan_id,),
        ).fetchone()

    if row is None:
        return None

    findings = json.loads(row["findings_json"])

    return {
        "id": row["id"],
        "scan_name": row["scan_name"],
        "region": row["region"],
        "source": row["source"],
        "created_at": row["created_at"],
        "finding_count": len(findings),
        "findings": findings,
    }
