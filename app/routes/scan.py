"""Routes for UC-3 Upload Image, UC-4 Analyze Image and UC-5 View Scan History."""
import os

from flask import (Blueprint, abort, current_app, jsonify, render_template, request,
                   send_from_directory, session, url_for)

from app import messages
from app.security import login_required
from app.services.detector import AnalysisError
from app.services.scan_service import (UploadRejectedError, analyze_upload, get_scan_for_user,
                                       get_user_scans)

bp = Blueprint("scan", __name__)


def load_own_scan(scan_id: int) -> dict:
    """Fetch a scan of the logged-in user; 404 if missing, 403 "Access denied" if not theirs."""
    try:
        scan = get_scan_for_user(scan_id, session["user_id"],
                                 current_app.config["CONFIDENCE_THRESHOLD"])
    except PermissionError:
        abort(403)
    if scan is None:
        abort(404)
    return scan


@bp.route("/upload")
@login_required("user")
def upload():
    """UC-3: show the Image Upload screen (FR-08)."""
    return render_template("upload.html")


@bp.route("/api/analyze", methods=["POST"])
@login_required("user")
def analyze():
    """UC-3 + UC-4: validate, analyse and save one image; answer in JSON.

    Called by static/js/upload.js with fetch(). Responses:
      201 {"scan_id", "label", "confidence", "display_label", "result_url"}
      400 {"error": "Please select an image" | "Unsupported file type or size"}
      500 {"error": "Analysis failed. Please try again"}
    """
    try:
        result = analyze_upload(session["user_id"], request.files.get("image"),
                                current_app.extensions["detector"], current_app.config)
    except UploadRejectedError as error:
        return jsonify(error=str(error)), 400
    except AnalysisError:
        current_app.logger.exception("Image analysis failed")
        return jsonify(error=messages.ANALYSIS_FAILED), 500

    result["result_url"] = url_for("scan.result", scan_id=result["scan_id"])
    return jsonify(result), 201


@bp.route("/results/<int:scan_id>")
@login_required("user")
def result(scan_id: int):
    """UC-4 / UC-5: Detection Results screen for one scan (FR-13..FR-15, FR-18)."""
    scan = load_own_scan(scan_id)
    image_available = bool(scan["image_path"]) and os.path.isfile(
        os.path.join(current_app.config["UPLOAD_FOLDER"], scan["image_path"]))
    return render_template("result.html", scan=scan, image_available=image_available,
                           notice=messages.ESTIMATE_NOTICE)


@bp.route("/results/<int:scan_id>/image")
@login_required("user")
def scan_image(scan_id: int):
    """Send the stored image for the preview - only to its owner (FR-19)."""
    scan = load_own_scan(scan_id)
    if not scan["image_path"]:
        abort(404)
    # send_from_directory refuses paths outside the uploads folder.
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], scan["image_path"])


@bp.route("/history")
@login_required("user")
def history():
    """UC-5: list the logged-in user's own scans, newest first (FR-18, FR-19)."""
    scans = get_user_scans(session["user_id"], current_app.config["CONFIDENCE_THRESHOLD"])
    return render_template("history.html", scans=scans)
