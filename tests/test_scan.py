"""Tests for UC-3 Upload Image and UC-4 Analyze Image and Display Result.

Requirements: FR-08..FR-17, NFR-S4. The model is the FakeModel from conftest.py.
"""
import io
import os

from app import db, messages
from tests.conftest import image_bytes


def post_image(client, stream, filename="photo.png", mimetype="image/png"):
    data = {"image": (stream, filename, mimetype)}
    return client.post("/api/analyze", data=data, content_type="multipart/form-data")


def count_scans(app) -> int:
    with app.app_context():
        return db.query_one("SELECT COUNT(*) AS n FROM scans")["n"]


def uploaded_files(app) -> list:
    return os.listdir(app.config["UPLOAD_FOLDER"])


# ---------- UC-3 Upload Image ----------

def test_uc3_fr08_upload_page_shows_form(user_client):
    page = user_client.get("/upload").get_data(as_text=True)
    assert 'id="upload-form"' in page
    assert messages.SELECT_IMAGE in page          # message given to the JavaScript


def test_uc3_no_file_selected(user_client, app):
    response = user_client.post("/api/analyze", data={}, content_type="multipart/form-data")
    assert response.status_code == 400
    assert response.get_json()["error"] == messages.SELECT_IMAGE
    assert count_scans(app) == 0


def test_uc3_fr10_unsupported_type_rejected_before_model(user_client, app, fake_model):
    fake_model.fail = True   # if the model were called, the test would get a 500
    response = post_image(user_client, io.BytesIO(b"GIF89a fake"), "anim.gif", "image/gif")
    assert response.status_code == 400
    assert response.get_json()["error"] == messages.UNSUPPORTED_FILE
    assert count_scans(app) == 0 and uploaded_files(app) == []


def test_uc3_fr10_oversize_file_rejected(user_client, app):
    big = io.BytesIO(b"\0" * (app.config["MAX_CONTENT_LENGTH"] + 1))
    response = post_image(user_client, big)
    assert response.status_code == 413
    assert response.get_json()["error"] == messages.UNSUPPORTED_FILE
    assert count_scans(app) == 0


def test_uc3_guest_cannot_upload(client):
    response = post_image(client, io.BytesIO(b"x"))
    assert response.status_code == 401


def test_uc3_admin_cannot_upload(admin_client):
    response = post_image(admin_client, io.BytesIO(b"x"))
    assert response.status_code == 403
    assert response.get_json()["error"] == messages.ACCESS_DENIED


# ---------- UC-4 Analyze Image and Display Result ----------

def test_uc4_fr11_fr12_fr17_successful_analysis_is_saved(user_client, app, fake_model):
    fake_model.label, fake_model.score = "Deepfake", 0.9312
    response = post_image(user_client, image_bytes("PNG"), "my face.png")
    body = response.get_json()

    assert response.status_code == 201
    assert body["label"] == "Fake" and body["display_label"] == "Fake"
    assert body["confidence"] == 93.12
    assert body["result_url"] == f"/results/{body['scan_id']}"

    with app.app_context():
        scan = db.query_one("SELECT * FROM scans WHERE scan_id = %s", (body["scan_id"],))
    assert scan["label"] == "Fake"
    assert float(scan["confidence"]) == 93.12
    assert scan["image_name"] == "my_face.png"           # cleaned by secure_filename
    assert scan["created_at"] is not None


def test_nfr_s4_file_stored_under_random_name(user_client, app):
    post_image(user_client, image_bytes("JPEG"), "../../evil.jpg", "image/jpeg")
    files = uploaded_files(app)
    assert len(files) == 1
    assert files[0] != "evil.jpg" and files[0].endswith(".jpg") and len(files[0]) == 36


def test_uc4_fr15_low_confidence_displayed_uncertain_but_stored_binary(user_client, app, fake_model):
    fake_model.label, fake_model.score = "Realism", 0.5999
    body = post_image(user_client, image_bytes()).get_json()
    assert body["display_label"] == "Uncertain"
    assert body["label"] == "Real"
    with app.app_context():
        assert db.query_one("SELECT label FROM scans")["label"] == "Real"


def test_uc4_fr13_confidence_60_shows_label(user_client, fake_model):
    fake_model.label, fake_model.score = "Realism", 0.60
    assert post_image(user_client, image_bytes()).get_json()["display_label"] == "Real"


def test_uc4_fr16_analysis_failure_shows_message_and_saves_nothing(user_client, app, fake_model):
    fake_model.fail = True
    response = post_image(user_client, image_bytes())
    body = response.get_json()
    assert response.status_code == 500
    assert body == {"error": messages.ANALYSIS_FAILED}   # no label, no confidence
    assert count_scans(app) == 0
    assert uploaded_files(app) == []                     # saved file was cleaned up


def test_nfr_r3_model_not_loaded_gives_analysis_failed(user_client, app):
    app.extensions["detector"] = None
    response = post_image(user_client, image_bytes())
    assert response.get_json()["error"] == messages.ANALYSIS_FAILED


def test_uc4_fr13_fr14_result_page_shows_label_confidence_and_notice(user_client, fake_model):
    fake_model.label, fake_model.score = "Deepfake", 0.875
    url = post_image(user_client, image_bytes(), "cat.png").get_json()["result_url"]
    page = user_client.get(url).get_data(as_text=True)
    assert "Fake" in page
    assert "87.50%" in page
    assert messages.ESTIMATE_NOTICE in page
    assert "cat.png" in page


def test_uc4_result_page_image_preview_is_served_to_owner(user_client):
    body = post_image(user_client, image_bytes()).get_json()
    response = user_client.get(f"/results/{body['scan_id']}/image")
    assert response.status_code == 200
    assert response.mimetype == "image/png"


def test_xss_image_name_is_escaped(user_client, make_scan):
    with user_client.session_transaction() as session:
        user_id = session["user_id"]
    scan_id = make_scan(user_id, "Real", 90, image_name="<script>alert(1)</script>.png")
    page = user_client.get(f"/results/{scan_id}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page
