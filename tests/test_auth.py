"""Tests for UC-1 Register Account, UC-2 Log In, UC-7 Log Out and access control.

Requirements: FR-01..FR-07, FR-21, NFR-S1, NFR-S2, NFR-S6.
"""
import time

from app import create_app, db, messages
from app.config import TestConfig
from app.services.auth_service import hash_password, verify_password
from tests.conftest import PASSWORD, login


def register(client, username="noura", email="noura@example.com", password="Secret123"):
    return client.post("/register", data={"username": username, "email": email,
                                          "password": password})


# ---------- Password hashing (NFR-S2) ----------

def test_nfr_s2_hash_is_not_plain_text_and_is_salted():
    first, second = hash_password("Secret123"), hash_password("Secret123")
    assert "Secret123" not in first
    assert first != second            # random salt -> different hashes
    assert verify_password(first, "Secret123")
    assert not verify_password(first, "wrong-pass1")


# ---------- UC-1 Register Account ----------

def test_uc1_fr01_register_success_redirects_to_login(client, app):
    response = register(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with app.app_context():
        user = db.query_one("SELECT * FROM users WHERE username = %s", ("noura",))
    assert user["role"] == "user"
    assert user["password_hash"] != "Secret123"
    page = client.get("/login").get_data(as_text=True)
    assert messages.REGISTER_SUCCESS in page


def test_uc1_fr02_missing_fields_are_rejected(client, app):
    response = register(client, username="", email="", password="")
    page = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "Username is required." in page
    assert "E-mail is required." in page
    assert "Password is required." in page
    with app.app_context():
        assert db.query_one("SELECT COUNT(*) AS n FROM users")["n"] == 0


def test_uc1_fr02_invalid_email_and_weak_password(client):
    page = register(client, email="not-an-email", password="onlyletters").get_data(as_text=True)
    assert "Please enter a valid e-mail address." in page
    assert "letters and digits" in page


def test_uc1_fr02_form_keeps_typed_values_but_not_password(client):
    page = register(client, email="bad", password="Secret123").get_data(as_text=True)
    assert 'value="noura"' in page
    assert "Secret123" not in page


def test_uc1_fr03_duplicate_username_rejected(client, make_user):
    make_user("noura")
    response = register(client, username="noura", email="other@example.com")
    assert response.status_code == 400
    assert messages.DUPLICATE_ACCOUNT in response.get_data(as_text=True)


def test_uc1_fr03_duplicate_email_ignores_case(client, make_user):
    make_user("noura")  # e-mail: noura@example.com
    response = register(client, username="another", email="NOURA@example.com")
    assert messages.DUPLICATE_ACCOUNT in response.get_data(as_text=True)


# ---------- UC-2 Log In ----------

def test_uc2_fr04_user_login_redirects_to_upload(client, make_user):
    make_user("sara")
    response = login(client, "sara")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/upload")


def test_uc2_fr04_admin_login_redirects_to_dashboard(client, make_user):
    make_user("admin", role="admin")
    response = login(client, "admin")
    assert response.headers["Location"].endswith("/admin/dashboard")


def test_uc2_fr05_wrong_password_shows_exact_message(client, make_user):
    make_user("sara")
    response = login(client, "sara", "WrongPass9")
    assert response.status_code == 401
    assert messages.LOGIN_FAILED in response.get_data(as_text=True)
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_uc2_fr05_unknown_username_shows_same_message(client):
    response = login(client, "nobody", PASSWORD)
    assert messages.LOGIN_FAILED in response.get_data(as_text=True)


def test_uc2_fr05_blank_fields_are_rejected(client):
    response = client.post("/login", data={"username": "", "password": ""})
    assert response.status_code == 401


def test_uc2_fr06_session_kept_between_protected_pages(user_client):
    assert user_client.get("/upload").status_code == 200
    assert user_client.get("/history").status_code == 200
    assert user_client.get("/upload").status_code == 200


def test_uc2_logged_in_user_visiting_login_goes_to_start_page(user_client):
    assert user_client.get("/login").headers["Location"].endswith("/upload")


# ---------- UC-7 Log Out ----------

def test_uc7_fr07_logout_ends_session(user_client):
    response = user_client.post("/logout")
    assert response.headers["Location"].endswith("/login")
    with user_client.session_transaction() as session:
        assert "user_id" not in session
    # The old session can no longer open protected pages.
    assert user_client.get("/upload").headers["Location"].endswith("/login")


def test_uc7_logout_requires_post(user_client):
    assert user_client.get("/logout").status_code == 405


# ---------- Access control (NFR-S1, FR-21) ----------

def test_nfr_s1_guest_is_redirected_to_login(client):
    for path in ("/upload", "/history", "/admin/dashboard"):
        response = client.get(path)
        assert response.status_code == 302, path
        assert response.headers["Location"].endswith("/login"), path


def test_fr21_user_cannot_open_admin_dashboard(user_client):
    response = user_client.get("/admin/dashboard")
    assert response.status_code == 403
    assert messages.ACCESS_DENIED in response.get_data(as_text=True)


def test_admin_cannot_open_user_pages(admin_client):
    assert admin_client.get("/upload").status_code == 403
    assert admin_client.get("/history").status_code == 403


# ---------- Session timeout (NFR-S6) ----------

def test_nfr_s6_session_expires_after_30_minutes_of_inactivity(user_client):
    with user_client.session_transaction() as session:
        session["last_activity"] = time.time() - 31 * 60
    response = user_client.get("/upload")
    assert response.headers["Location"].endswith("/login")
    assert messages.SESSION_EXPIRED in user_client.get("/login").get_data(as_text=True)


def test_nfr_s6_session_still_valid_after_29_minutes(user_client):
    with user_client.session_transaction() as session:
        session["last_activity"] = time.time() - 29 * 60
    assert user_client.get("/upload").status_code == 200


# ---------- CSRF protection ----------

def test_csrf_post_without_token_is_rejected(tmp_path):
    app = create_app(TestConfig, WTF_CSRF_ENABLED=True,
                     SQLITE_PATH=str(tmp_path / "x.db"), UPLOAD_FOLDER=str(tmp_path))
    response = app.test_client().post("/login", data={"username": "a", "password": "b"})
    assert response.status_code == 400
    assert messages.FORM_EXPIRED in response.get_data(as_text=True)
