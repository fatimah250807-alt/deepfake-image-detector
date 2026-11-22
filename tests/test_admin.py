"""Tests for UC-6 View Administrator Dashboard. Requirements: FR-20..FR-23, NFR-R3."""
from app import db, messages
from app.services.stats_service import get_admin_statistics


def test_uc6_fr20_admin_can_open_dashboard(admin_client):
    response = admin_client.get("/admin/dashboard")
    assert response.status_code == 200
    assert "Administrator dashboard" in response.get_data(as_text=True)


def test_uc6_fr21_user_gets_access_denied_on_page_and_api(user_client):
    for url in ("/admin/dashboard", "/api/admin/statistics"):
        response = user_client.get(url)
        assert response.status_code == 403, url
        assert messages.ACCESS_DENIED in response.get_data(as_text=True)


def test_uc6_fr21_guest_cannot_read_statistics(client):
    assert client.get("/api/admin/statistics").status_code == 401


def test_uc6_no_data_yet_with_zero_counts(admin_client):
    stats = admin_client.get("/api/admin/statistics").get_json()
    assert stats["message"] == messages.NO_DATA
    assert stats["total_scans"] == stats["real_count"] == stats["fake_count"] == 0
    assert stats["total_users"] == 0              # the admin is not counted as a user
    assert stats["average_confidence"] is None


def test_uc6_fr22_fr23_aggregates_are_correct(admin_client, make_user, make_scan):
    sara, noura = make_user("sara"), make_user("noura")
    make_scan(sara, "Real", 90.00)
    make_scan(sara, "Fake", 80.00)
    make_scan(noura, "Fake", 55.50)               # displayed Uncertain, still counted as Fake
    stats = admin_client.get("/api/admin/statistics").get_json()
    assert stats["total_users"] == 2
    assert stats["total_scans"] == 3
    assert stats["real_count"] == 1
    assert stats["fake_count"] == 2
    assert stats["average_confidence"] == 75.17   # (90 + 80 + 55.5) / 3 = 75.1666...
    assert stats["message"] is None


def test_fr22_service_counts_only_registered_users(app, make_user):
    make_user("admin", role="admin")
    make_user("sara")
    with app.app_context():
        assert get_admin_statistics()["total_users"] == 1


def test_nfr_r3_database_failure_shows_clear_error(admin_client, app):
    with app.app_context():                        # simulate a broken database
        db.get_db().executescript("DROP TABLE scans;")
        db.close_db()
    response = admin_client.get("/api/admin/statistics")
    assert response.status_code == 503
    assert response.get_json()["error"] == messages.SERVICE_UNAVAILABLE
