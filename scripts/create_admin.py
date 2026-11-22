"""Create an Administrator account directly in the database.

Administrators are never created through the public registration page
(SRS Table 2.1). Usage (from the project folder, with .env configured):

    python -m scripts.create_admin

You will be asked for a username, e-mail and password (the password is
not shown while typing). The same validation rules as registration apply.
"""
import getpass
import sys
from datetime import datetime

from app import create_app, db
from app.services.auth_service import hash_password, username_or_email_exists
from app.validators import validate_registration


def create_admin(username: str, email: str, password: str) -> int:
    """Insert an account with role 'admin' and return its user_id."""
    return db.execute(
        "INSERT INTO users (username, email, password_hash, role, created_at) "
        "VALUES (%s, %s, %s, 'admin', %s)",
        (username, email.lower(), hash_password(password), datetime.now()),
    )


def main() -> int:
    app = create_app(LOAD_MODEL=False)  # no need to load the AI model here
    with app.app_context():
        username = input("Admin username: ").strip()
        email = input("Admin e-mail: ").strip()
        password = getpass.getpass("Admin password: ")

        errors = validate_registration(username, email, password, app.config)
        if errors:
            print("\n".join(errors))
            return 1
        if username_or_email_exists(username, email):
            print("Username or email already exists")
            return 1
        user_id = create_admin(username, email, password)
        print(f"Administrator '{username}' created (user_id={user_id}).")
        return 0


if __name__ == "__main__":
    sys.exit(main())
