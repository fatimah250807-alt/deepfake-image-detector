"""Scan logic: saving uploads, running the analysis, storing and reading scans.

Related requirements: FR-08..FR-12, FR-16..FR-19, NFR-S4.
"""
import os
import uuid
from datetime import datetime
from typing import Callable, Mapping, Optional

from PIL import Image
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app import db
from app.services.detector import classify_confidence, predict_image
from app.validators import validate_image


class UploadRejectedError(Exception):
    """The uploaded file failed validation; the message is shown to the user (FR-10)."""


def save_uploaded_image(file: FileStorage, upload_folder: str) -> tuple[str, str]:
    """Store a validated upload under a random, safe name (NFR-S4).

    Returns (display_name, stored_name).
    - stored_name: random uuid + extension, e.g. "3f2a...9c.png". The user's
      file name is never used as a path, so it cannot overwrite files or
      escape the uploads folder.
    - display_name: the original name cleaned by secure_filename(), kept only
      so the user recognises the image in the history list.
    """
    extension = file.filename.rsplit(".", 1)[-1].lower()
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    display_name = secure_filename(file.filename)
    if "." not in display_name:            # e.g. a name made only of Arabic letters
        display_name = f"image.{extension}"
    file.save(os.path.join(upload_folder, stored_name))
    return display_name[:255], stored_name


def save_scan(user_id: int, image_name: str, image_path: str,
              label: str, confidence: float) -> int:
    """Insert one completed scan for the user and return its scan_id (FR-17)."""
    return db.execute(
        "INSERT INTO scans (user_id, image_name, image_path, label, confidence, created_at) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (user_id, image_name, image_path, label, confidence, datetime.now()),
    )


def analyze_upload(user_id: int, file: Optional[FileStorage],
                   classifier: Optional[Callable], config: Mapping) -> dict:
    """Full upload-and-analyse flow: UC-3 includes UC-4.

    1. validate the file          (UploadRejectedError if invalid)
    2. save it under a safe name
    3. run the model              (AnalysisError if it fails)
    4. save the scan in the database
    If step 3 or 4 fails, the saved file is deleted, so no half-finished
    scan is left behind (UC-4 alternative flow).
    """
    error = validate_image(file, config)
    if error:
        raise UploadRejectedError(error)

    image_name, stored_name = save_uploaded_image(file, config["UPLOAD_FOLDER"])
    full_path = os.path.join(config["UPLOAD_FOLDER"], stored_name)
    try:
        with Image.open(full_path) as image:
            prediction = predict_image(classifier, image, config["MODEL_LABEL_MAP"])
        scan_id = save_scan(user_id, image_name, stored_name,
                            prediction.label, prediction.confidence)
    except Exception:
        os.remove(full_path)
        raise

    return {
        "scan_id": scan_id,
        "label": prediction.label,                    # stored binary label
        "confidence": prediction.confidence,
        "display_label": classify_confidence(prediction.label, prediction.confidence,
                                             config["CONFIDENCE_THRESHOLD"]),
    }


def _with_display_label(scan: dict, threshold: float) -> dict:
    """Add the 'display_label' (Real / Fake / Uncertain) to a scan row."""
    scan["confidence"] = float(scan["confidence"])    # MySQL returns Decimal
    scan["display_label"] = classify_confidence(scan["label"], scan["confidence"], threshold)
    return scan


def get_user_scans(user_id: int, threshold: float) -> list[dict]:
    """Return ONLY this user's scans, newest first (FR-18, FR-19)."""
    rows = db.query_all(
        "SELECT scan_id, image_name, label, confidence, created_at FROM scans "
        "WHERE user_id = %s ORDER BY created_at DESC, scan_id DESC",
        (user_id,),
    )
    return [_with_display_label(row, threshold) for row in rows]


def get_scan_for_user(scan_id: int, user_id: int, threshold: float) -> Optional[dict]:
    """Return one scan's details if it belongs to this user (FR-18, FR-19).

    Returns None if the scan does not exist.
    Raises PermissionError if it belongs to another user.
    """
    scan = db.query_one(
        "SELECT scan_id, user_id, image_name, image_path, label, confidence, created_at "
        "FROM scans WHERE scan_id = %s",
        (scan_id,),
    )
    if scan is None:
        return None
    if scan["user_id"] != user_id:
        raise PermissionError("This scan belongs to another user")
    return _with_display_label(scan, threshold)
