"""Shared test setup (Pytest fixtures).

Every test gets:
  - a fresh, empty SQLite database in a temporary folder (no MySQL needed)
  - a temporary uploads folder
  - a FakeModel instead of the real AI model (fast and predictable)
"""
import io
import os
from datetime import datetime

import pytest
from PIL import Image

from app import create_app, db
from app.config import TestConfig
from app.services.auth_service import hash_password

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema_sqlite.sql")
PASSWORD = "Passw0rd1"


class FakeModel:
    """Pretends to be the Hugging Face pipeline.

    A test can change .label / .score to control the answer, or set
    .fail = True to simulate a model crash.
    """

    def __init__(self):
        self.label = "Deepfake"
        self.score = 0.93
        self.fail = False

    def __call__(self, _image):
        if self.fail:
            raise RuntimeError("simulated model crash")
        other = "Realism" if self.label == "Deepfake" else "Deepfake"
        return [{"label": self.label, "score": self.score},
                {"label": other, "score": 1 - self.score}]


@pytest.fixture
def app(tmp_path):
    app = create_app(TestConfig,
                     SQLITE_PATH=str(tmp_path / "test.db"),
                     UPLOAD_FOLDER=str(tmp_path / "uploads"))
    with app.app_context():
        with open(SCHEMA_PATH, encoding="utf-8") as schema:
            db.get_db().executescript(schema.read())
        db.close_db()
    app.extensions["detector"] = FakeModel()
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def fake_model(app) -> FakeModel:
    return app.extensions["detector"]


@pytest.fixture
def make_user(app):
    """Factory: make_user("sara") inserts an account and returns its user_id."""
    def _make_user(username: str, role: str = "user", password: str = PASSWORD) -> int:
        with app.app_context():
            user_id = db.execute(
                "INSERT INTO users (username, email, password_hash, role, created_at) "
                "VALUES (%s, %s, %s, %s, %s)",
                (username, f"{username}@example.com", hash_password(password), role,
                 datetime.now()),
            )
            db.close_db()
            return user_id
    return _make_user


@pytest.fixture
def make_scan(app):
    """Factory: insert a scan row directly (used to prepare history/dashboard data)."""
    def _make_scan(user_id: int, label: str, confidence: float,
                   created_at: datetime | None = None, image_name: str = "photo.jpg") -> int:
        with app.app_context():
            scan_id = db.execute(
                "INSERT INTO scans "
                "(user_id, image_name, image_path, label, confidence, created_at) "
                "VALUES (%s, %s, NULL, %s, %s, %s)",
                (user_id, image_name, label, confidence, created_at or datetime.now()),
            )
            db.close_db()
            return scan_id
    return _make_scan


def login(client, username: str, password: str = PASSWORD):
    """Log in through the real login form."""
    return client.post("/login", data={"username": username, "password": password})


@pytest.fixture
def user_client(client, make_user):
    """A test browser already logged in as the Registered User 'sara'."""
    make_user("sara")
    login(client, "sara")
    return client


@pytest.fixture
def admin_client(client, make_user):
    """A test browser already logged in as the Administrator 'admin'."""
    make_user("admin", role="admin")
    login(client, "admin")
    return client


def image_bytes(fmt: str = "PNG", size: tuple = (64, 64)) -> io.BytesIO:
    """Create a small real image in memory (no files needed)."""
    buffer = io.BytesIO()
    Image.new("RGB", size, "blue").save(buffer, format=fmt)
    buffer.seek(0)
    return buffer
