
import sqlite3
from datetime import datetime, timezone
from typing import Any

from backend.services.scan_history import (
    get_connection,
    initialize_database,
)
from backend.services.finding_lifecycle import (
    initialize_lifecycle_tables,
)


VALID_STATUSES = {
    "OPEN",
    "IN_PROGRESS",
    "COMPLETED",
}

ALLOWED_TRANSITIONS = {
    "OPEN": {"IN_PROGRESS"},
    "IN_PROGRESS": {"OPEN", "COMPLETED"},
    "COMPLETED": set(),
}

VALID_CLASSIFICATIONS = {
    "CONFIRMED_FACT",
    "HYPOTHESIS",
    "RECOMMENDATION",
}

VALID_EVIDENCE_SOURCES = {
    "MOCK",
    "LOG",
    "CONFIGURATION",
    "OBSERVATION",
}


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def initialize_investigation_tables() -> None:
    """Create investigation tables without changing existing tables."""

    initialize_database()
    initialize_lifecycle_tables()

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS investigations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                objective TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'OPEN',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (finding_id)
                    REFERENCES finding_lifecycle(id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS investigation_evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                investigation_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                classification TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_reference TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (investigation_id)
                    REFERENCES investigations(id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS investigation_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                investigation_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                classification TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (investigation_id)
                    REFERENCES investigations(id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS investigation_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                investigation_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (investigation_id)
                    REFERENCES investigations(id)
                    ON DELETE CASCADE
            )
            """
        )


def _record_event(
    connection: sqlite3.Connection,
    investigation_id: int,
    event_type: str,
    description: str,
) -> None:
    connection.execute(
        """
        INSERT INTO investigation_events (
            investigation_id,
            event_type,
            description,
            created_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            investigation_id,
            event_type,
            description,
            _timestamp(),
        ),
    )


def _investigation_to_dict(
    row: sqlite3.Row,
) -> dict[str, Any]:
    return {
        "id": row["id"],
        "finding_id": row["finding_id"],
        "title": row["title"],
        "objective": row["objective"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_investigations(
    finding_id: int | None = None,
) -> list[dict[str, Any]]:
    initialize_investigation_tables()

    with get_connection() as connection:
        if finding_id is None:
            rows = connection.execute(
                """
                SELECT *
                FROM investigations
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT *
                FROM investigations
                WHERE finding_id = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (finding_id,),
            ).fetchall()

    return [_investigation_to_dict(row) for row in rows]


def get_investigation(
    investigation_id: int,
) -> dict[str, Any] | None:
    initialize_investigation_tables()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM investigations
            WHERE id = ?
            """,
            (investigation_id,),
        ).fetchone()

        if row is None:
            return None

        investigation = _investigation_to_dict(row)

        evidence = connection.execute(
            """
            SELECT *
            FROM investigation_evidence
            WHERE investigation_id = ?
            ORDER BY id ASC
            """,
            (investigation_id,),
        ).fetchall()

        notes = connection.execute(
            """
            SELECT *
            FROM investigation_notes
            WHERE investigation_id = ?
            ORDER BY id ASC
            """,
            (investigation_id,),
        ).fetchall()

        events = connection.execute(
            """
            SELECT *
            FROM investigation_events
            WHERE investigation_id = ?
            ORDER BY id ASC
            """,
            (investigation_id,),
        ).fetchall()

    investigation["evidence"] = [dict(item) for item in evidence]
    investigation["notes"] = [dict(item) for item in notes]
    investigation["events"] = [dict(item) for item in events]

    return investigation


def create_investigation(
    finding_id: int,
    title: str,
    objective: str = "",
) -> dict[str, Any] | None:
    initialize_investigation_tables()

    cleaned_title = title.strip()
    cleaned_objective = objective.strip()

    if not cleaned_title:
        raise ValueError("Investigation title cannot be empty")

    now = _timestamp()

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        finding = connection.execute(
            """
            SELECT id
            FROM finding_lifecycle
            WHERE id = ?
            """,
            (finding_id,),
        ).fetchone()

        if finding is None:
            return None

        cursor = connection.execute(
            """
            INSERT INTO investigations (
                finding_id,
                title,
                objective,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, 'OPEN', ?, ?)
            """,
            (
                finding_id,
                cleaned_title,
                cleaned_objective,
                now,
                now,
            ),
        )

        investigation_id = int(cursor.lastrowid)

        _record_event(
            connection,
            investigation_id,
            "CREATED",
            "Investigation created.",
        )

    return get_investigation(investigation_id)


def update_investigation_status(
    investigation_id: int,
    new_status: str,
    note: str = "",
) -> dict[str, Any] | None:
    initialize_investigation_tables()

    if new_status not in VALID_STATUSES:
        raise ValueError("Invalid investigation status")

    cleaned_note = note.strip()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, status
            FROM investigations
            WHERE id = ?
            """,
            (investigation_id,),
        ).fetchone()

        if row is None:
            return None

        previous_status = row["status"]

        if new_status == previous_status:
            raise ValueError("Investigation already has this status")

        if new_status not in ALLOWED_TRANSITIONS[previous_status]:
            raise ValueError(
                f"Transition from {previous_status} "
                f"to {new_status} is not allowed"
            )

        now = _timestamp()

        connection.execute(
            """
            UPDATE investigations
            SET status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (new_status, now, investigation_id),
        )

        description = (
            f"Status changed from {previous_status} to {new_status}."
        )

        if cleaned_note:
            description += f" Note: {cleaned_note}"

        _record_event(
            connection,
            investigation_id,
            "STATUS_CHANGED",
            description,
        )

    return get_investigation(investigation_id)


def add_investigation_note(
    investigation_id: int,
    content: str,
    classification: str,
) -> dict[str, Any] | None:
    initialize_investigation_tables()

    if classification not in VALID_CLASSIFICATIONS:
        raise ValueError("Invalid note classification")

    cleaned_content = content.strip()

    if not cleaned_content:
        raise ValueError("Note content cannot be empty")

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id
            FROM investigations
            WHERE id = ?
            """,
            (investigation_id,),
        ).fetchone()

        if row is None:
            return None

        now = _timestamp()

        connection.execute(
            """
            INSERT INTO investigation_notes (
                investigation_id,
                content,
                classification,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                investigation_id,
                cleaned_content,
                classification,
                now,
            ),
        )

        _record_event(
            connection,
            investigation_id,
            "NOTE_ADDED",
            f"{classification} note added.",
        )

        connection.execute(
            """
            UPDATE investigations
            SET updated_at = ?
            WHERE id = ?
            """,
            (now, investigation_id),
        )

    return get_investigation(investigation_id)


def add_investigation_evidence(
    investigation_id: int,
    title: str,
    description: str,
    classification: str,
    source_type: str,
    source_reference: str = "",
) -> dict[str, Any] | None:
    initialize_investigation_tables()

    if classification not in VALID_CLASSIFICATIONS:
        raise ValueError("Invalid evidence classification")

    if source_type not in VALID_EVIDENCE_SOURCES:
        raise ValueError("Invalid evidence source type")

    cleaned_title = title.strip()
    cleaned_description = description.strip()

    if not cleaned_title or not cleaned_description:
        raise ValueError("Evidence title and description are required")

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id
            FROM investigations
            WHERE id = ?
            """,
            (investigation_id,),
        ).fetchone()

        if row is None:
            return None

        now = _timestamp()

        connection.execute(
            """
            INSERT INTO investigation_evidence (
                investigation_id,
                title,
                description,
                classification,
                source_type,
                source_reference,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                investigation_id,
                cleaned_title,
                cleaned_description,
                classification,
                source_type,
                source_reference.strip(),
                now,
            ),
        )

        _record_event(
            connection,
            investigation_id,
            "EVIDENCE_ADDED",
            f"Evidence added: {cleaned_title} ({classification}).",
        )

        connection.execute(
            """
            UPDATE investigations
            SET updated_at = ?
            WHERE id = ?
            """,
            (now, investigation_id),
        )

    return get_investigation(investigation_id)
