from typing import Any


def finding_identity(finding: dict[str, Any]) -> tuple[str, str]:
    """Return the stable identity of a finding."""

    return (
        finding.get("bucket_name", ""),
        finding.get("check", ""),
    )


def compare_scans(
    older_scan: dict[str, Any],
    newer_scan: dict[str, Any],
) -> dict[str, Any]:
    """Compare two scans and report finding and risk changes."""

    older_findings = {
        finding_identity(finding): finding
        for finding in older_scan["findings"]
    }

    newer_findings = {
        finding_identity(finding): finding
        for finding in newer_scan["findings"]
    }

    older_keys = set(older_findings)
    newer_keys = set(newer_findings)

    new_keys = newer_keys - older_keys
    resolved_keys = older_keys - newer_keys
    unchanged_keys = older_keys & newer_keys

    new_findings = [
        newer_findings[key]
        for key in sorted(new_keys)
    ]

    resolved_findings = [
        older_findings[key]
        for key in sorted(resolved_keys)
    ]

    unchanged_findings = []
    risk_changes = []

    for key in sorted(unchanged_keys):
        older_finding = older_findings[key]
        newer_finding = newer_findings[key]

        old_score = older_finding.get("risk_score", 0)
        new_score = newer_finding.get("risk_score", 0)
        score_delta = new_score - old_score

        unchanged_findings.append(
            {
                "identity": {
                    "bucket_name": key[0],
                    "check": key[1],
                },
                "finding": newer_finding,
                "older_risk_score": old_score,
                "newer_risk_score": new_score,
                "risk_score_delta": score_delta,
            }
        )

        if score_delta != 0:
            risk_changes.append(
                {
                    "bucket_name": key[0],
                    "check": key[1],
                    "older_risk_score": old_score,
                    "newer_risk_score": new_score,
                    "risk_score_delta": score_delta,
                }
            )

    older_total = sum(
        finding.get("risk_score", 0)
        for finding in older_scan["findings"]
    )

    newer_total = sum(
        finding.get("risk_score", 0)
        for finding in newer_scan["findings"]
    )

    total_delta = newer_total - older_total

    if total_delta > 0:
        trend = "increased"
    elif total_delta < 0:
        trend = "decreased"
    else:
        trend = "unchanged"

    return {
        "older_scan": {
            "id": older_scan["id"],
            "scan_name": older_scan["scan_name"],
            "region": older_scan["region"],
            "created_at": older_scan["created_at"],
        },
        "newer_scan": {
            "id": newer_scan["id"],
            "scan_name": newer_scan["scan_name"],
            "region": newer_scan["region"],
            "created_at": newer_scan["created_at"],
        },
        "summary": {
            "new_findings": len(new_findings),
            "resolved_findings": len(resolved_findings),
            "unchanged_findings": len(unchanged_findings),
            "risk_changes": len(risk_changes),
        },
        "aggregate_risk": {
            "older_total_score": older_total,
            "newer_total_score": newer_total,
            "score_delta": total_delta,
            "trend": trend,
            "calculation": (
                "Sum of individual finding risk scores; "
                "not normalized to a 0-100 scale."
            ),
        },
        "new_findings": new_findings,
        "resolved_findings": resolved_findings,
        "unchanged_findings": unchanged_findings,
        "risk_changes": risk_changes,
    }