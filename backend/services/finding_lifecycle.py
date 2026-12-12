import json
import sqlite3

from datetime import datetime, timezone
from typing import Any

from backend.services.scan_history import (
    get_connection,
    initialize_database,
)


VALID_STATUSES = {
    "OPEN",
    "ACKNOWLEDGED",
    "IN_PROGRESS",
    "RESOLVED",
}


ALLOWED_TRANSITIONS = {
    "OPEN": {"ACKNOWLEDGED"},
    "ACKNOWLEDGED": {"OPEN", "IN_PROGRESS"},
    "IN_PROGRESS": {"OPEN", "ACKNOWLEDGED", "RESOLVED"},
    "RESOLVED": set(),
}


def _timestamp() -> str:
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def initialize_lifecycle_tables() -> None:
    """Create finding lifecycle and audit event tables."""

    initialize_database()

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS finding_lifecycle (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                region TEXT NOT NULL,
                source TEXT NOT NULL,
                bucket_name TEXT NOT NULL,
                check_name TEXT NOT NULL,
                status TEXT NOT NULL,
                remediation_notes TEXT NOT NULL DEFAULT '',
                finding_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                UNIQUE (
                    region,
                    source,
                    bucket_name,
                    check_name
                )
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS finding_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id INTEGER NOT NULL,
                previous_status TEXT,
                new_status TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (finding_id)
                    REFERENCES finding_lifecycle(id)
                    ON DELETE CASCADE
            )
            """
        )


def _record_event(
    connection: sqlite3.Connection,
    finding_id: int,
    previous_status: str | None,
    new_status: str,
    note: str,
) -> None:
    """Insert one finding lifecycle audit event."""

    connection.execute(
        """
        INSERT INTO finding_events (
            finding_id,
            previous_status,
            new_status,
            note,
            created_at
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            finding_id,
            previous_status,
            new_status,
            note,
            _timestamp(),
        ),
    )


def register_scan_findings(
    region: str,
    source: str,
    findings: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Register WARNING findings from a completed scan.

    Existing remediation statuses are preserved.
    Previously resolved findings are reopened if rediscovered.
    """

    initialize_lifecycle_tables()

    registered = 0
    refreshed = 0
    reopened = 0

    now = _timestamp()

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        for finding in findings:
            if finding.get("status") != "WARNING":
                continue

            bucket_name = finding.get("bucket_name", "")
            check_name = finding.get("check", "")

            if not bucket_name or not check_name:
                continue

            row = connection.execute(
                """
                SELECT id, status
                FROM finding_lifecycle
                WHERE region = ?
                  AND source = ?
                  AND bucket_name = ?
                  AND check_name = ?
                """,
                (
                    region,
                    source,
                    bucket_name,
                    check_name,
                ),
            ).fetchone()

            finding_json = json.dumps(
                finding,
                ensure_ascii=False,
            )

            if row is None:
                cursor = connection.execute(
                    """
                    INSERT INTO finding_lifecycle (
                        region,
                        source,
                        bucket_name,
                        check_name,
                        status,
                        remediation_notes,
                        finding_json,
                        created_at,
                        updated_at,
                        last_seen_at
                    )
                    VALUES (?, ?, ?, ?, ?, '', ?, ?, ?, ?)
                    """,
                    (
                        region,
                        source,
                        bucket_name,
                        check_name,
                        "OPEN",
                        finding_json,
                        now,
                        now,
                        now,
                    ),
                )

                finding_id = int(cursor.lastrowid)

                _record_event(
                    connection,
                    finding_id,
                    None,
                    "OPEN",
                    "Automatically registered from a scan.",
                )

                registered += 1

            else:
                finding_id = int(row["id"])
                previous_status = row["status"]

                if previous_status == "RESOLVED":
                    connection.execute(
                        """
                        UPDATE finding_lifecycle
                        SET status = 'OPEN',
                            finding_json = ?,
                            updated_at = ?,
                            last_seen_at = ?
                        WHERE id = ?
                        """,
                        (
                            finding_json,
                            now,
                            now,
                            finding_id,
                        ),
                    )

                    _record_event(
                        connection,
                        finding_id,
                        "RESOLVED",
                        "OPEN",
                        "Finding reappeared in a subsequent scan.",
                    )

                    reopened += 1

                else:
                    connection.execute(
                        """
                        UPDATE finding_lifecycle
                        SET finding_json = ?,
                            last_seen_at = ?
                        WHERE id = ?
                        """,
                        (
                            finding_json,
                            now,
                            finding_id,
                        ),
                    )

                    refreshed += 1

    return {
        "registered": registered,
        "refreshed": refreshed,
        "reopened": reopened,
    }


def _finding_to_dict(
    row: sqlite3.Row,
) -> dict[str, Any]:
    """Convert a lifecycle database row into a dictionary."""

    return {
        "id": row["id"],
        "region": row["region"],
        "source": row["source"],
        "bucket_name": row["bucket_name"],
        "check": row["check_name"],
        "status": row["status"],
        "remediation_notes": row["remediation_notes"],
        "finding": json.loads(row["finding_json"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "last_seen_at": row["last_seen_at"],
    }


def list_findings(
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Return tracked findings, optionally filtered by status."""

    initialize_lifecycle_tables()

    if status is not None and status not in VALID_STATUSES:
        raise ValueError("Invalid finding status")

    with get_connection() as connection:
        if status is None:
            rows = connection.execute(
                """
                SELECT *
                FROM finding_lifecycle
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT *
                FROM finding_lifecycle
                WHERE status = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (status,),
            ).fetchall()

    return [_finding_to_dict(row) for row in rows]


def get_finding(
    finding_id: int,
) -> dict[str, Any] | None:
    """Retrieve a finding and its complete event history."""

    initialize_lifecycle_tables()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM finding_lifecycle
            WHERE id = ?
            """,
            (finding_id,),
        ).fetchone()

        if row is None:
            return None

        finding = _finding_to_dict(row)

        events = connection.execute(
            """
            SELECT
                id,
                previous_status,
                new_status,
                note,
                created_at
            FROM finding_events
            WHERE finding_id = ?
            ORDER BY id ASC
            """,
            (finding_id,),
        ).fetchall()

    finding["events"] = [
        dict(event) for event in events
    ]

    return finding


def update_finding_status(
    finding_id: int,
    new_status: str,
    note: str = "",
) -> dict[str, Any] | None:
    """Update a finding's status and record the change."""

    initialize_lifecycle_tables()

    if new_status not in VALID_STATUSES:
        raise ValueError("Invalid finding status")

    cleaned_note = note.strip()

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        row = connection.execute(
            """
            SELECT id, status
            FROM finding_lifecycle
            WHERE id = ?
            """,
            (finding_id,),
        ).fetchone()

        if row is None:
            return None

        previous_status = row["status"]

        if new_status == previous_status and not cleaned_note:
            raise ValueError(
                "Provide a different status or a remediation note"
            )

        if new_status != previous_status:
            allowed = ALLOWED_TRANSITIONS[previous_status]

            if new_status not in allowed:
                raise ValueError(
                    f"Transition from {previous_status} "
                    f"to {new_status} is not allowed"
                )

        now = _timestamp()

        connection.execute(
            """
            UPDATE finding_lifecycle
            SET status = ?,
                remediation_notes = CASE
                    WHEN ? != '' THEN ?
                    ELSE remediation_notes
                END,
                updated_at = ?
            WHERE id = ?
            """,
            (
                new_status,
                cleaned_note,
                cleaned_note,
                now,
                finding_id,
            ),
        )

        _record_event(
            connection,
            finding_id,
            previous_status,
            new_status,
            cleaned_note,
        )

    return get_finding(finding_id)