
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from backend.services.scan_history import (
    get_connection,
    initialize_database,
)
from backend.services.investigation import (
    initialize_investigation_tables,
)


VALID_ACTION_STATUSES = {
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "SIMULATED",
}


def _timestamp() -> str:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def _build_playbook_actions(
    finding: dict[str, Any],
) -> list[dict[str, str]]:
    """Generate deterministic response actions for supported S3 findings."""

    check = finding.get("check")
    severity = str(finding.get("severity", "MEDIUM")).upper()

    if check == "s3_bucket_policy":
        return [
            {
                "action_key": "REVIEW_POLICY",
                "title": "Inspect the wildcard-principal policy",
                "description": (
                    "Review the policy statement containing Principal '*'. "
                    "Inspect its Effect, Action, Resource and Condition."
                ),
                "rationale": (
                    "A wildcard principal can grant broad access, "
                    "depending on the complete authorization context."
                ),
                "risk_level": severity,
            },
            {
                "action_key": "ASSESS_EFFECTIVE_ACCESS",
                "title": "Assess effective bucket permissions",
                "description": (
                    "Review identity policies, bucket policies, access "
                    "point policies and other applicable access controls."
                ),
                "rationale": (
                    "A wildcard principal alone does not prove that "
                    "the bucket is publicly accessible."
                ),
                "risk_level": severity,
            },
            {
                "action_key": "RECOMMEND_POLICY_RESTRICTION",
                "title": "Recommend least-privilege policy changes",
                "description": (
                    "If broad access is unnecessary, prepare a policy "
                    "using the specific account, role or service that "
                    "requires access."
                ),
                "rationale": (
                    "Restricting unnecessary principals helps reduce "
                    "unintended access."
                ),
                "risk_level": severity,
            },
            {
                "action_key": "VALIDATE_POLICY",
                "title": "Validate the proposed policy",
                "description": (
                    "Test intended access and review the final policy "
                    "before any deployment."
                ),
                "rationale": (
                    "Policy changes must preserve legitimate application "
                    "and service access."
                ),
                "risk_level": severity,
            },
        ]

    if check == "s3_public_access_block":
        return [
            {
                "action_key": "REVIEW_PUBLIC_ACCESS_SETTINGS",
                "title": "Review all four public-access protections",
                "description": (
                    "Inspect BlockPublicAcls, IgnorePublicAcls, "
                    "BlockPublicPolicy and RestrictPublicBuckets."
                ),
                "rationale": (
                    "Missing or disabled protections may increase "
                    "the risk of unintended public access."
                ),
                "risk_level": severity,
            },
            {
                "action_key": "ASSESS_ACCESS_REQUIREMENTS",
                "title": "Review access requirements and exceptions",
                "description": (
                    "Determine whether any public-access exception "
                    "is required by a documented business need."
                ),
                "rationale": (
                    "Security changes should account for legitimate "
                    "application and business requirements."
                ),
                "risk_level": severity,
            },
            {
                "action_key": "RECOMMEND_PROTECTION",
                "title": "Recommend appropriate access protections",
                "description": (
                    "Prepare a recommendation to enable appropriate "
                    "account-level and bucket-level public-access "
                    "protections."
                ),
                "rationale": (
                    "Enabling suitable protections helps prevent "
                    "common public-access paths."
                ),
                "risk_level": severity,
            },
            {
                "action_key": "VALIDATE_ACCESS_CONFIGURATION",
                "title": "Validate the access configuration",
                "description": (
                    "Review bucket policies, access point policies "
                    "and object permissions after the proposed changes."
                ),
                "rationale": (
                    "Public-access-block settings alone do not prove "
                    "that every possible access path is safe."
                ),
                "risk_level": severity,
            },
        ]

    raise ValueError(
        f"No response playbook is available for check: {check}"
    )


def initialize_response_tables() -> None:
    """Create response plan, action and audit tables."""

    initialize_database()
    initialize_investigation_tables()

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS response_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                investigation_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (investigation_id)
                    REFERENCES investigations(id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS response_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                action_key TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                rationale TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
                reviewer TEXT NOT NULL DEFAULT '',
                review_note TEXT NOT NULL DEFAULT '',
                simulation_result TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (plan_id)
                    REFERENCES response_plans(id)
                    ON DELETE CASCADE,
                UNIQUE (plan_id, action_key)
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS response_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                action_id INTEGER,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (plan_id)
                    REFERENCES response_plans(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (action_id)
                    REFERENCES response_actions(id)
                    ON DELETE CASCADE
            )
            """
        )


def _record_response_event(
    connection: sqlite3.Connection,
    plan_id: int,
    action_id: int | None,
    event_type: str,
    actor: str,
    description: str,
) -> None:
    """Record one response workflow audit event."""

    connection.execute(
        """
        INSERT INTO response_events (
            plan_id,
            action_id,
            event_type,
            actor,
            description,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            plan_id,
            action_id,
            event_type,
            actor,
            description,
            _timestamp(),
        ),
    )


def _refresh_response_plan_status(
    connection: sqlite3.Connection,
    plan_id: int,
    now: str,
) -> None:
    """Recalculate plan status from the current action states."""

    plan = connection.execute(
        """
        SELECT status
        FROM response_plans
        WHERE id = ?
        """,
        (plan_id,),
    ).fetchone()

    if plan is None:
        return

    counts = connection.execute(
        """
        SELECT
            COUNT(*) AS total_count,
            SUM(
                CASE WHEN status = 'SIMULATED'
                THEN 1 ELSE 0 END
            ) AS simulated_count,
            SUM(
                CASE WHEN status = 'REJECTED'
                THEN 1 ELSE 0 END
            ) AS rejected_count,
            SUM(
                CASE
                    WHEN status NOT IN ('SIMULATED', 'REJECTED')
                    THEN 1
                    ELSE 0
                END
            ) AS unresolved_count
        FROM response_actions
        WHERE plan_id = ?
        """,
        (plan_id,),
    ).fetchone()

    total = counts["total_count"]
    simulated = counts["simulated_count"] or 0
    rejected = counts["rejected_count"] or 0
    unresolved = counts["unresolved_count"] or 0

    if total == 0 or unresolved > 0:
        new_status = "OPEN"
    elif simulated == total:
        new_status = "COMPLETED"
    elif rejected == total:
        new_status = "REJECTED"
    else:
        new_status = "PARTIALLY_COMPLETED"

    old_status = plan["status"]

    connection.execute(
        """
        UPDATE response_plans
        SET status = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (new_status, now, plan_id),
    )

    if new_status != old_status:
        _record_response_event(
            connection,
            plan_id,
            None,
            "PLAN_STATUS_CHANGED",
            "SYSTEM",
            (
                f"Response plan status changed from {old_status} "
                f"to {new_status}."
            ),
        )


def _response_plan_to_dict(
    row: sqlite3.Row,
) -> dict[str, Any]:
    return {
        "id": row["id"],
        "investigation_id": row["investigation_id"],
        "title": row["title"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_response_plans(
    investigation_id: int | None = None,
) -> list[dict[str, Any]]:
    """List response plans, optionally filtered by investigation."""

    initialize_response_tables()

    with get_connection() as connection:
        if investigation_id is None:
            rows = connection.execute(
                """
                SELECT *
                FROM response_plans
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT *
                FROM response_plans
                WHERE investigation_id = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (investigation_id,),
            ).fetchall()

    return [_response_plan_to_dict(row) for row in rows]


def get_response_plan(
    plan_id: int,
) -> dict[str, Any] | None:
    """Retrieve a response plan with its actions and audit history."""

    initialize_response_tables()

    with get_connection() as connection:
        plan_row = connection.execute(
            """
            SELECT *
            FROM response_plans
            WHERE id = ?
            """,
            (plan_id,),
        ).fetchone()

        if plan_row is None:
            return None

        plan = _response_plan_to_dict(plan_row)

        actions = connection.execute(
            """
            SELECT *
            FROM response_actions
            WHERE plan_id = ?
            ORDER BY id ASC
            """,
            (plan_id,),
        ).fetchall()

        events = connection.execute(
            """
            SELECT *
            FROM response_events
            WHERE plan_id = ?
            ORDER BY id ASC
            """,
            (plan_id,),
        ).fetchall()

    plan["actions"] = [dict(row) for row in actions]
    plan["events"] = [dict(row) for row in events]

    return plan


def create_response_plan(
    investigation_id: int,
    title: str,
) -> dict[str, Any] | None:
    """Create a response plan and generate its recommended actions."""

    initialize_response_tables()

    cleaned_title = title.strip()

    if not cleaned_title:
        raise ValueError("Response plan title cannot be empty")

    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        investigation = connection.execute(
            """
            SELECT
                i.id,
                f.finding_json
            FROM investigations AS i
            JOIN finding_lifecycle AS f
                ON f.id = i.finding_id
            WHERE i.id = ?
            """,
            (investigation_id,),
        ).fetchone()

        if investigation is None:
            return None

        finding = json.loads(investigation["finding_json"])
        actions = _build_playbook_actions(finding)
        now = _timestamp()

        cursor = connection.execute(
            """
            INSERT INTO response_plans (
                investigation_id,
                title,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, 'OPEN', ?, ?)
            """,
            (
                investigation_id,
                cleaned_title,
                now,
                now,
            ),
        )

        plan_id = int(cursor.lastrowid)

        _record_response_event(
            connection,
            plan_id,
            None,
            "PLAN_CREATED",
            "SYSTEM",
            "Response plan created with rule-based recommendations.",
        )

        for action in actions:
            action_cursor = connection.execute(
                """
                INSERT INTO response_actions (
                    plan_id,
                    action_key,
                    title,
                    description,
                    rationale,
                    risk_level,
                    status,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'PENDING_APPROVAL', ?, ?)
                """,
                (
                    plan_id,
                    action["action_key"],
                    action["title"],
                    action["description"],
                    action["rationale"],
                    action["risk_level"],
                    now,
                    now,
                ),
            )

            _record_response_event(
                connection,
                plan_id,
                int(action_cursor.lastrowid),
                "ACTION_RECOMMENDED",
                "SYSTEM",
                f"Recommended action: {action['title']}",
            )

    return get_response_plan(plan_id)


def approve_response_action(
    action_id: int,
    reviewer: str,
    note: str = "",
) -> dict[str, Any] | None:
    """Approve a pending action. Does not execute remediation."""

    initialize_response_tables()

    cleaned_reviewer = reviewer.strip()
    cleaned_note = note.strip()

    if not cleaned_reviewer:
        raise ValueError("Reviewer is required")

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, plan_id, status
            FROM response_actions
            WHERE id = ?
            """,
            (action_id,),
        ).fetchone()

        if row is None:
            return None

        if row["status"] != "PENDING_APPROVAL":
            raise ValueError("Only pending actions can be approved")

        now = _timestamp()

        connection.execute(
            """
            UPDATE response_actions
            SET status = 'APPROVED',
                reviewer = ?,
                review_note = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                cleaned_reviewer,
                cleaned_note,
                now,
                action_id,
            ),
        )

        _record_response_event(
            connection,
            int(row["plan_id"]),
            action_id,
            "ACTION_APPROVED",
            cleaned_reviewer,
            cleaned_note or "Action approved for local simulation.",
        )

        connection.execute(
            """
            UPDATE response_plans
            SET updated_at = ?
            WHERE id = ?
            """,
            (now, row["plan_id"]),
        )

    return get_response_plan(int(row["plan_id"]))


def reject_response_action(
    action_id: int,
    reviewer: str,
    reason: str,
) -> dict[str, Any] | None:
    """Reject a pending action and record the reason."""

    initialize_response_tables()

    cleaned_reviewer = reviewer.strip()
    cleaned_reason = reason.strip()

    if not cleaned_reviewer:
        raise ValueError("Reviewer is required")

    if not cleaned_reason:
        raise ValueError("Rejection reason is required")

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, plan_id, status
            FROM response_actions
            WHERE id = ?
            """,
            (action_id,),
        ).fetchone()

        if row is None:
            return None

        if row["status"] != "PENDING_APPROVAL":
            raise ValueError("Only pending actions can be rejected")

        now = _timestamp()

        connection.execute(
            """
            UPDATE response_actions
            SET status = 'REJECTED',
                reviewer = ?,
                review_note = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                cleaned_reviewer,
                cleaned_reason,
                now,
                action_id,
            ),
        )

        _record_response_event(
            connection,
            int(row["plan_id"]),
            action_id,
            "ACTION_REJECTED",
            cleaned_reviewer,
            cleaned_reason,
        )

        _refresh_response_plan_status(
            connection,
            int(row["plan_id"]),
            now,
        )

    return get_response_plan(int(row["plan_id"]))


def simulate_response_action(
    action_id: int,
    note: str = "",
) -> dict[str, Any] | None:
    """Simulate an approved action without changing cloud resources."""

    initialize_response_tables()

    cleaned_note = note.strip()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, plan_id, action_key, title, status
            FROM response_actions
            WHERE id = ?
            """,
            (action_id,),
        ).fetchone()

        if row is None:
            return None

        if row["status"] != "APPROVED":
            raise ValueError("Only approved actions can be simulated")

        now = _timestamp()

        result = (
            "SIMULATION ONLY: "
            f"'{row['title']}' was simulated successfully. "
            "No AWS API calls were made and no cloud resources "
            "or configurations were changed."
        )

        if cleaned_note:
            result += f" Analyst note: {cleaned_note}"

        connection.execute(
            """
            UPDATE response_actions
            SET status = 'SIMULATED',
                simulation_result = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                result,
                now,
                action_id,
            ),
        )

        _record_response_event(
            connection,
            int(row["plan_id"]),
            action_id,
            "ACTION_SIMULATED",
            "SYSTEM",
            result,
        )

        _refresh_response_plan_status(
            connection,
            int(row["plan_id"]),
            now,
        )

    return get_response_plan(int(row["plan_id"]))
