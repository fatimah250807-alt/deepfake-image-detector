"""Unit tests for validators.py: registration rules (FR-02) and image rules (FR-09, FR-10)."""
import io

import pytest
from werkzeug.datastructures import FileStorage

from app import messages
from app.config import TestConfig
from app.validators import is_strong_password, is_valid_email, validate_image, validate_registration
from tests.conftest import image_bytes

RULES = {key: getattr(TestConfig, key) for key in dir(TestConfig) if key.isupper()}


def upload(stream, filename="photo.png", mimetype="image/png") -> FileStorage:
    return FileStorage(stream=stream, filename=filename, content_type=mimetype)


# ---------- Registration (FR-02) ----------

def test_fr02_valid_registration_has_no_errors():
    assert validate_registration("sara_1", "sara@example.com", "abcd1234", RULES) == []


@pytest.mark.parametrize("username", ["ab", "a" * 31, "bad name", "sara!"])
def test_fr02_invalid_usernames(username):
    assert len(validate_registration(username, "s@example.com", "abcd1234", RULES)) == 1


@pytest.mark.parametrize("email", ["sara", "sara@", "@example.com", "sara @x.com"])
def test_fr02_invalid_emails(email):
    assert not is_valid_email(email)


@pytest.mark.parametrize("password,ok", [
    ("abcd1234", True),     # exactly 8, letters + digits
    ("abc1234", False),     # 7 characters
    ("abcdefgh", False),    # no digit
    ("12345678", False),    # no letter
])
def test_fr02_password_rules(password, ok):
    assert is_strong_password(password, 8) is ok


# ---------- Image upload (FR-09, FR-10) ----------

def test_fr09_valid_png_and_jpeg_accepted():
    assert validate_image(upload(image_bytes("PNG")), RULES) is None
    assert validate_image(upload(image_bytes("JPEG"), "pic.jpg", "image/jpeg"), RULES) is None


def test_uc3_no_file_selected():
    assert validate_image(None, RULES) == messages.SELECT_IMAGE
    assert validate_image(upload(io.BytesIO(b""), filename=""), RULES) == messages.SELECT_IMAGE


def test_fr10_wrong_extension_rejected():
    assert validate_image(upload(image_bytes("PNG"), "photo.gif"), RULES) == messages.UNSUPPORTED_FILE
    assert validate_image(upload(image_bytes("PNG"), "photo"), RULES) == messages.UNSUPPORTED_FILE


def test_fr10_wrong_mime_type_rejected():
    file = upload(image_bytes("PNG"), mimetype="application/pdf")
    assert validate_image(file, RULES) == messages.UNSUPPORTED_FILE


def test_fr10_text_file_renamed_to_png_rejected():
    fake = upload(io.BytesIO(b"this is not an image" * 10), "virus.png")
    assert validate_image(fake, RULES) == messages.UNSUPPORTED_FILE


def test_fr10_real_gif_renamed_to_png_rejected():
    assert validate_image(upload(image_bytes("GIF"), "anim.png"), RULES) == messages.UNSUPPORTED_FILE


def test_fr10_empty_file_rejected():
    assert validate_image(upload(io.BytesIO(b"")), RULES) == messages.UNSUPPORTED_FILE


def test_fr09_size_limit_boundary():
    limit = RULES["MAX_IMAGE_BYTES"]
    png = image_bytes("PNG").getvalue()
    # Extra bytes after the PNG end marker are ignored by image readers,
    # which lets us build valid images of an exact size.
    exactly_5mb = png + b"\0" * (limit - len(png))
    over_5mb = exactly_5mb + b"\0"
    assert validate_image(upload(io.BytesIO(exactly_5mb)), RULES) is None
    assert validate_image(upload(io.BytesIO(over_5mb)), RULES) == messages.UNSUPPORTED_FILE


def test_validate_image_rewinds_stream_for_saving():
    file = upload(image_bytes("PNG"))
    validate_image(file, RULES)
    assert file.stream.tell() == 0
