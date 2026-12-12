from fastapi import APIRouter, HTTPException, Query

from backend.services.scan_comparison import compare_scans
from backend.services.scan_history import get_scan, list_scans


router = APIRouter(
    prefix="/scans/history",
    tags=["Scan History"],
)


@router.get("/")
def scan_history():
    """Return all previously saved scans."""

    scans = list_scans()

    return {
        "total": len(scans),
        "scans": scans,
    }


@router.get("/compare")
def scan_history_comparison(
    older_scan_id: int = Query(gt=0),
    newer_scan_id: int = Query(gt=0),
):
    """Compare two historical scans."""

    if older_scan_id == newer_scan_id:
        raise HTTPException(
            status_code=400,
            detail="Cannot compare a scan with itself",
        )

    older_scan = get_scan(older_scan_id)
    newer_scan = get_scan(newer_scan_id)

    if older_scan is None or newer_scan is None:
        raise HTTPException(
            status_code=404,
            detail="One or both scan history records were not found",
        )

    if older_scan["region"] != newer_scan["region"]:
        raise HTTPException(
            status_code=400,
            detail="Cannot compare scans from different regions",
        )

    if older_scan["source"] != newer_scan["source"]:
        raise HTTPException(
            status_code=400,
            detail="Cannot compare scans from different data sources",
        )

    return compare_scans(
        older_scan,
        newer_scan,
    )


@router.get("/{scan_id}")
def scan_history_detail(scan_id: int):
    """Return one historical scan."""

    scan = get_scan(scan_id)

    if scan is None:
        raise HTTPException(
            status_code=404,
            detail="Scan history record not found",
        )

    return scan