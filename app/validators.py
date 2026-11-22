"""Input validation for registration (FR-02) and image upload (FR-09, FR-10).

These functions only check data; they do not touch the database or files.
The same rules are repeated in the browser (static/js) for quick feedback,
but the server check here is the one that really protects the system.
"""
import os
import re
from typing import Mapping, Optional

from PIL import Image
from werkzeug.datastructures import FileStorage

from app import messages

# Letters, digits and underscore only (keeps usernames simple and safe to display).
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")
# A practical e-mail check: something@something.something, no spaces.
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email: str) -> bool:
    """Return True if the text looks like an e-mail address."""
    return bool(EMAIL_PATTERN.match(email))


def is_strong_password(password: str, min_length: int) -> bool:
    """Return True if the password has min_length+ characters, a letter and a digit."""
    has_letter = any(ch.isalpha() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    return len(password) >= min_length and has_letter and has_digit


def validate_registration(username: str, email: str, password: str,
                          rules: Mapping) -> list[str]:
    """Check the registration form and return a list of error messages (FR-02).

    An empty list means every field is valid. ``rules`` is the app config,
    which holds the length limits (NFR-M3).
    """
    errors = []

    if not username:
        errors.append("Username is required.")
    elif not (rules["USERNAME_MIN_LENGTH"] <= len(username) <= rules["USERNAME_MAX_LENGTH"]):
        errors.append(f"Username must be {rules['USERNAME_MIN_LENGTH']}-"
                      f"{rules['USERNAME_MAX_LENGTH']} characters long.")
    elif not USERNAME_PATTERN.match(username):
        errors.append("Username may contain only letters, digits and underscores.")

    if not email:
        errors.append("E-mail is required.")
    elif len(email) > rules["EMAIL_MAX_LENGTH"] or not is_valid_email(email):
        errors.append("Please enter a valid e-mail address.")

    if not password:
        errors.append("Password is required.")
    elif (len(password) > rules["PASSWORD_MAX_LENGTH"]
          or not is_strong_password(password, rules["PASSWORD_MIN_LENGTH"])):
        errors.append(f"Password must be at least {rules['PASSWORD_MIN_LENGTH']} "
                      "characters and contain both letters and digits.")

    return errors


def get_file_size(file: FileStorage) -> int:
    """Return the size of an uploaded file in bytes without reading it into memory."""
    file.stream.seek(0, os.SEEK_END)
    size = file.stream.tell()
    file.stream.seek(0)
    return size


def validate_image(file: Optional[FileStorage], rules: Mapping) -> Optional[str]:
    """Check an uploaded image (FR-09, FR-10, NFR-S4).

    Returns None when the image is valid, otherwise the error message to show.
    Four checks, from cheapest to strongest:
      1. file extension is .jpg/.jpeg/.png
      2. MIME type sent by the browser is image/jpeg or image/png
      3. size is between 1 byte and 5 MB
      4. Pillow can really open it AND its real format is JPEG or PNG
    Checks 1 and 2 can be faked by renaming a file, which is why check 4
    exists: the file content itself must be a real JPEG/PNG image.
    """
    if file is None or not file.filename:
        return messages.SELECT_IMAGE

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in rules["ALLOWED_EXTENSIONS"]:
        return messages.UNSUPPORTED_FILE

    if file.mimetype not in rules["ALLOWED_MIME_TYPES"]:
        return messages.UNSUPPORTED_FILE

    size = get_file_size(file)
    if size == 0 or size > rules["MAX_IMAGE_BYTES"]:
        return messages.UNSUPPORTED_FILE

    try:
        with Image.open(file.stream) as image:
            real_format = image.format
            image.verify()  # detects broken or fake image files
    except Exception:
        return messages.UNSUPPORTED_FILE
    finally:
        file.stream.seek(0)  # rewind so the file can be saved afterwards

    if real_format not in rules["ALLOWED_PIL_FORMATS"]:
        return messages.UNSUPPORTED_FILE
    return None
