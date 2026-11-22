"""Routes for UC-6 View Administrator Dashboard."""
from flask import Blueprint, jsonify, render_template

from app import messages
from app.security import login_required
from app.services.stats_service import get_admin_statistics

bp = Blueprint("admin", __name__)


@bp.route("/admin/dashboard")
@login_required("admin")
def dashboard():
    """UC-6: show the Admin Dashboard page; only Administrators may open it (FR-20, FR-21).

    The numbers are loaded by static/js/dashboard.js from the API below.
    """
    return render_template("admin_dashboard.html")


@bp.route("/api/admin/statistics")
@login_required("admin")
def statistics():
    """Return the dashboard statistics as JSON (FR-22, FR-23).

    When there are no scans, "message" is "No data yet" and counts are 0 (UC-6 alt. 2).
    """
    stats = get_admin_statistics()
    stats["message"] = None if stats["has_data"] else messages.NO_DATA
    return jsonify(stats)
