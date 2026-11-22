"""Session and access-control helpers used by the routes.

Related requirements: FR-06, FR-19, FR-21, NFR-S1, NFR-S3, NFR-S6.
"""
import time
from functools import wraps
from typing import Callable

from flask import abort, current_app, flash, jsonify, redirect, request, session, url_for

from app import messages


def is_api_request() -> bool:
    """Return True for JavaScript (fetch) calls, which expect JSON instead of HTML pages."""
    return request.path.startswith("/api/")


def start_session(user: dict) -> None:
    """Log the user in by storing their id, name and role in the session (FR-06)."""
    session.clear()  # drop any old session data (prevents session fixation)
    session.permanent = True
    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["last_activity"] = time.time()


def enforce_session_timeout() -> None:
    """End the session after 30 minutes without activity (NFR-S6).

    Runs before every request. Each request counts as activity and restarts
    the 30-minute timer.
    """
    if "user_id" not in session:
        return
    timeout_seconds = current_app.config["SESSION_TIMEOUT_MINUTES"] * 60
    now = time.time()
    if now - session.get("last_activity", now) > timeout_seconds:
        session.clear()
        if not is_api_request():
            flash(messages.SESSION_EXPIRED, "info")
        return
    session["last_activity"] = now


def login_required(role: str) -> Callable:
    """Protect a route so only a logged-in user with the given role can open it.

    - Guest (not logged in): sent to the Login page (NFR-S1), or 401 for API calls.
    - Logged in with the wrong role: "Access denied" with HTTP 403 (FR-21).

    Usage:  @login_required("user")   or   @login_required("admin")
    """
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                if is_api_request():
                    return jsonify(error=messages.LOGIN_REQUIRED), 401
                flash(messages.LOGIN_REQUIRED, "info")
                return redirect(url_for("auth.login"))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def add_security_headers(response):
    """Add browser security headers to every response."""
    response.headers["X-Content-Type-Options"] = "nosniff"   # no MIME-type guessing
    response.headers["X-Frame-Options"] = "DENY"             # no embedding in other sites
    response.headers["Referrer-Policy"] = "same-origin"
    return response
