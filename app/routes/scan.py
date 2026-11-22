"""Routes for UC-3 Upload Image, UC-4 Analyze Image and UC-5 View Scan History."""
from flask import Blueprint, current_app, render_template

from app.security import login_required

bp = Blueprint("scan", __name__)


@bp.route("/upload")
@login_required("user")
def upload():
    """UC-3: show the Image Upload screen (FR-08)."""
    return render_template("upload.html",
                           max_mb=current_app.config["MAX_IMAGE_SIZE_MB"])


@bp.route("/history")
@login_required("user")
def history():
    """UC-5: show the Scan History screen (FR-18)."""
    return render_template("history.html", scans=[])
