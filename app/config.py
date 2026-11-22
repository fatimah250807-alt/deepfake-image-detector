"""Central configuration file (NFR-M3).

Every value the team may want to change (confidence threshold, maximum
image size, session timeout, model name, database settings) lives here.
Secrets such as passwords are read from the ".env" file, never written in code.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()  # reads the .env file in the project folder (if it exists)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    """Settings used when the application runs normally."""

    # --- Security ---
    SECRET_KEY = os.getenv("SECRET_KEY", "")
    SESSION_COOKIE_HTTPONLY = True          # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE = "Lax"         # extra protection against CSRF
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # --- Session timeout (NFR-S6) ---
    SESSION_TIMEOUT_MINUTES = 30
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=SESSION_TIMEOUT_MINUTES)

    # --- Database (MySQL) ---
    DB_ENGINE = "mysql"
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "deepfake_detector")

    # --- AI model (FR-11, NFR-M4) ---
    MODEL_NAME = "prithivMLmods/Deep-Fake-Detector-v2-Model"
    # Maps the model's own label names to the two labels our system stores.
    # To swap the model, change MODEL_NAME and this map only.
    MODEL_LABEL_MAP = {"Realism": "Real", "Deepfake": "Fake"}
    LOAD_MODEL = True                       # load the model once at start-up (NFR-P2)

    # --- Result display (FR-13, FR-15) ---
    CONFIDENCE_THRESHOLD = 60.0             # below this, the result is shown as "Uncertain"

    # --- Image upload rules (FR-09) ---
    MAX_IMAGE_SIZE_MB = 5
    MAX_IMAGE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
    ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}
    ALLOWED_PIL_FORMATS = {"JPEG", "PNG"}   # the real format detected by Pillow
    # Flask refuses requests bigger than this. A small margin (64 KB) is added
    # for the other form fields; the exact 5 MB check is done in validators.py.
    MAX_CONTENT_LENGTH = MAX_IMAGE_BYTES + 64 * 1024
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

    # --- Registration rules (FR-02) ---
    USERNAME_MIN_LENGTH = 3
    USERNAME_MAX_LENGTH = 30                # matches users.username VARCHAR(30)
    EMAIL_MAX_LENGTH = 100                  # matches users.email VARCHAR(100)
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_MAX_LENGTH = 128


class TestConfig(Config):
    """Settings used by the automated tests (Pytest).

    Tests use a temporary SQLite file instead of MySQL and a fake model,
    so they run fast and do not touch real data.
    """

    TESTING = True
    SECRET_KEY = "test-secret-key"
    DB_ENGINE = "sqlite"
    LOAD_MODEL = False
    WTF_CSRF_ENABLED = False                # one dedicated test turns CSRF back on
