"""Tests for UC-5 View Scan History. Requirements: FR-18, FR-19, NFR-S3."""
from datetime import datetime, timedelta

from app import messages
from app.services.scan_service import get_user_scans
from tests.conftest import login


def current_user_id(client) -> int:
    with client.session_transaction() as session:
        return session["user_id"]


def test_uc5_empty_history_shows_message(user_client):
    page = user_client.get("/history").get_data(as_text=True)
    assert messages.NO_SCANS in page


def test_uc5_fr18_history_lists_scans_newest_first(user_client, make_scan):
    user_id = current_user_id(user_client)
    now = datetime.now()
    make_scan(user_id, "Real", 91.5, now - timedelta(days=2), "old.jpg")
    make_scan(user_id, "Fake", 77.25, now, "new.jpg")
    page = user_client.get("/history").get_data(as_text=True)
    assert messages.NO_SCANS not in page
    assert page.index("new.jpg") < page.index("old.jpg")
    assert "77.25%" in page and "91.50%" in page


def test_uc5_fr15_history_shows_uncertain_for_low_confidence(user_client, make_scan):
    make_scan(current_user_id(user_client), "Fake", 59.99)
    assert "Uncertain" in user_client.get("/history").get_data(as_text=True)


def test_uc5_fr18_select_scan_shows_details(user_client, make_scan):
    scan_id = make_scan(current_user_id(user_client), "Real", 64.0, image_name="beach.jpg")
    page = user_client.get(f"/results/{scan_id}").get_data(as_text=True)
    assert "beach.jpg" in page and "64.00%" in page
    assert "Image preview not available" in page          # no file stored for this row


def test_uc5_fr19_history_never_shows_other_users_scans(client, make_user, make_scan):
    sara, noura = make_user("sara"), make_user("noura")
    make_scan(sara, "Real", 90, image_name="sara_private.jpg")
    make_scan(noura, "Fake", 80, image_name="noura_photo.jpg")
    login(client, "noura")
    page = client.get("/history").get_data(as_text=True)
    assert "noura_photo.jpg" in page
    assert "sara_private.jpg" not in page


def test_uc5_fr19_other_users_scan_details_access_denied(client, make_user, make_scan):
    sara = make_user("sara")
    make_user("noura")
    sara_scan = make_scan(sara, "Real", 90)
    login(client, "noura")
    for url in (f"/results/{sara_scan}", f"/results/{sara_scan}/image"):
        response = client.get(url)
        assert response.status_code == 403, url
        assert messages.ACCESS_DENIED in response.get_data(as_text=True)


def test_uc5_missing_scan_returns_404(user_client):
    assert user_client.get("/results/9999").status_code == 404


def test_fr19_get_user_scans_filters_by_owner(app, make_user, make_scan):
    sara, noura = make_user("sara"), make_user("noura")
    make_scan(sara, "Real", 90)
    make_scan(sara, "Fake", 70)
    make_scan(noura, "Fake", 80)
    with app.app_context():
        scans = get_user_scans(sara, 60.0)
    assert len(scans) == 2
