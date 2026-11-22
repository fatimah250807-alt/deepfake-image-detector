"""Administrator statistics (FR-22, FR-23).

All numbers are calculated by MySQL with aggregate functions (COUNT, SUM,
AVG), so the server never loads thousands of rows into memory (NFR-P4, NFR-P5).
"""
from app import db


def get_admin_statistics() -> dict:
    """Return the dashboard numbers.

    total_users        - registered user accounts (administrators not counted)
    total_scans        - completed scans
    real_count         - scans whose stored label is Real
    fake_count         - scans whose stored label is Fake
    average_confidence - average confidence in %, or None when there are no scans
    has_data           - False when there are no scans yet ("No data yet")

    Real/Fake counts use the stored binary label, so a scan displayed as
    "Uncertain" is still counted under its model label (FR-15, FR-23).
    """
    users = db.query_one("SELECT COUNT(*) AS total_users FROM users WHERE role = 'user'")
    scans = db.query_one(
        "SELECT COUNT(*) AS total_scans, "
        "       SUM(CASE WHEN label = 'Real' THEN 1 ELSE 0 END) AS real_count, "
        "       SUM(CASE WHEN label = 'Fake' THEN 1 ELSE 0 END) AS fake_count, "
        "       AVG(confidence) AS average_confidence "
        "FROM scans"
    )
    total_scans = int(scans["total_scans"])
    average = scans["average_confidence"]   # NULL (None) when the table is empty
    return {
        "total_users": int(users["total_users"]),
        "total_scans": total_scans,
        "real_count": int(scans["real_count"] or 0),
        "fake_count": int(scans["fake_count"] or 0),
        "average_confidence": round(float(average), 2) if average is not None else None,
        "has_data": total_scans > 0,
    }
