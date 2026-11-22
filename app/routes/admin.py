"""Routes for UC-6 View Administrator Dashboard."""
from flask import Blueprint, render_template

from app.security import login_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/dashboard")
@login_required("admin")
def dashboard():
    """UC-6: show the Admin Dashboard page; only Administrators may open it (FR-20, FR-21)."""
    return render_template("admin_dashboard.html")
