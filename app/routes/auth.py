"""Routes for UC-1 Register Account, UC-2 Log In and UC-7 Log Out.

Routes stay thin: they read the form, call a service, and choose the page.
"""
from flask import (Blueprint, current_app, flash, redirect, render_template, request,
                   session, url_for)

from app import messages
from app.security import start_session
from app.services.auth_service import DuplicateAccountError, authenticate_user, register_user
from app.validators import validate_registration

bp = Blueprint("auth", __name__)


def home_for_role(role: str) -> str:
    """Return the start page URL for a role: Admin Dashboard or Image Upload (UC-2 step 4)."""
    return url_for("admin.dashboard") if role == "admin" else url_for("scan.upload")


@bp.route("/")
def index():
    """Send guests to Login and logged-in users to their start page."""
    if "user_id" in session:
        return redirect(home_for_role(session["role"]))
    return redirect(url_for("auth.login"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    """UC-1: show the registration form and create the account (FR-01..FR-03)."""
    if "user_id" in session:
        return redirect(home_for_role(session["role"]))

    if request.method == "GET":
        return render_template("register.html", errors=[], form={})

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    errors = validate_registration(username, email, password, current_app.config)
    if not errors:
        try:
            register_user(username, email, password)
            flash(messages.REGISTER_SUCCESS, "success")
            return redirect(url_for("auth.login"))
        except DuplicateAccountError:
            errors = [messages.DUPLICATE_ACCOUNT]

    # Show the form again with the typed values (never the password).
    form = {"username": username, "email": email}
    return render_template("register.html", errors=errors, form=form), 400


@bp.route("/login", methods=["GET", "POST"])
def login():
    """UC-2: check the credentials, start the session and redirect by role (FR-04..FR-06)."""
    if "user_id" in session:
        return redirect(home_for_role(session["role"]))

    if request.method == "GET":
        return render_template("login.html", error=None, username="")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    user = authenticate_user(username, password) if username and password else None

    if user is None:
        return render_template("login.html", error=messages.LOGIN_FAILED,
                               username=username), 401

    start_session(user)
    return redirect(home_for_role(user["role"]))


@bp.route("/logout", methods=["POST"])
def logout():
    """UC-7: end the session and return to the Login page (FR-07).

    POST (not GET) so another website cannot log the user out with a link;
    the form carries a CSRF token.
    """
    session.clear()
    flash(messages.LOGGED_OUT, "success")
    return redirect(url_for("auth.login"))
