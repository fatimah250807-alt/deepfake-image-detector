"""Account logic: password hashing, registration and credential checking.

Related requirements: FR-01..FR-05, NFR-S2.
"""
from datetime import datetime
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from app import db


class DuplicateAccountError(Exception):
    """Raised when the username or e-mail is already registered (FR-03)."""


def hash_password(password: str) -> str:
    """Return a salted one-way hash of the password (NFR-S2).

    Werkzeug uses the scrypt algorithm and a random salt, so two users with
    the same password still get different hashes.
    """
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Return True if the typed password matches the stored hash."""
    return check_password_hash(password_hash, password)


def username_or_email_exists(username: str, email: str) -> bool:
    """Return True if another account already uses this username or e-mail (FR-03).

    The comparison ignores upper/lower case, so "Sara" and "sara" count as the same.
    """
    row = db.query_one(
        "SELECT user_id FROM users WHERE LOWER(username) = LOWER(%s) OR LOWER(email) = LOWER(%s)",
        (username, email),
    )
    return row is not None


def register_user(username: str, email: str, password: str) -> int:
    """Create a new Registered User account and return its user_id (FR-01).

    The fields must already be validated (validators.validate_registration).
    Public registration always creates role 'user'; administrators are only
    created directly in the database.
    Raises DuplicateAccountError if the username or e-mail is taken (FR-03).
    """
    if username_or_email_exists(username, email):
        raise DuplicateAccountError()
    try:
        return db.execute(
            "INSERT INTO users (username, email, password_hash, role, created_at) "
            "VALUES (%s, %s, %s, 'user', %s)",
            (username, email.lower(), hash_password(password), datetime.now()),
        )
    except db.DuplicateRecordError as exc:
        # Two people registered the same name at the same moment.
        raise DuplicateAccountError() from exc


def authenticate_user(username: str, password: str) -> Optional[dict]:
    """Return the account (user_id, username, role) if the credentials are correct (FR-04, FR-05).

    Returns None for an unknown username OR a wrong password, so an attacker
    cannot tell which of the two was wrong.
    """
    user = db.query_one(
        "SELECT user_id, username, password_hash, role FROM users WHERE username = %s",
        (username,),
    )
    if user is None or not verify_password(user["password_hash"], password):
        return None
    return {"user_id": user["user_id"], "username": user["username"], "role": user["role"]}
