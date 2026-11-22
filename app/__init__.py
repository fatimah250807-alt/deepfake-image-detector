"""Application factory: builds and configures the Flask app.

create_app() is called once when the server starts. It loads the
configuration, turns on CSRF protection, registers the routes, sets up
error pages and loads the AI model ONCE (NFR-P2).
"""
import logging
import os

from flask import Flask, jsonify, render_template
from flask_wtf.csrf import CSRFError, CSRFProtect

from app import db, messages
from app.config import Config
from app.security import add_security_headers, enforce_session_timeout, is_api_request
from app.services.detector import load_model

csrf = CSRFProtect()


def create_app(config_class: type = Config, **overrides) -> Flask:
    """Create the Flask app. Tests pass TestConfig and extra settings in ``overrides``."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config.update(overrides)

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env and set it.")

    logging.basicConfig(level=logging.INFO)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    csrf.init_app(app)                                  # CSRF tokens on every POST
    app.teardown_appcontext(db.close_db)                # close DB connection after each request
    app.before_request(enforce_session_timeout)         # 30-minute inactivity timeout
    app.after_request(add_security_headers)
    # Lets templates use the exact SRS messages, e.g. {{ messages.SELECT_IMAGE }}
    app.context_processor(lambda: {"messages": messages})

    from app.routes import admin, auth, scan
    app.register_blueprint(auth.bp)
    app.register_blueprint(scan.bp)
    app.register_blueprint(admin.bp)

    register_error_handlers(app)

    # The model is stored on the app so every request shares the same copy.
    # Tests set LOAD_MODEL = False and put a fake model here instead.
    app.extensions["detector"] = (
        load_model(app.config["MODEL_NAME"]) if app.config["LOAD_MODEL"] else None
    )
    return app


def error_response(message: str, status: int):
    """Return an error as JSON (for JavaScript calls) or as an HTML page.

    Users only ever see a short friendly message, never a stack trace.
    """
    if is_api_request():
        return jsonify(error=message), status
    return render_template("error.html", message=message, status=status), status


def register_error_handlers(app: Flask) -> None:
    """Connect HTTP errors and exceptions to friendly messages."""

    @app.errorhandler(403)
    def forbidden(_error):
        return error_response(messages.ACCESS_DENIED, 403)

    @app.errorhandler(404)
    def not_found(_error):
        return error_response(messages.PAGE_NOT_FOUND, 404)

    @app.errorhandler(413)
    def too_large(_error):
        # The upload was bigger than MAX_CONTENT_LENGTH (FR-10).
        return error_response(messages.UNSUPPORTED_FILE, 413)

    @app.errorhandler(CSRFError)
    def csrf_failed(_error):
        return error_response(messages.FORM_EXPIRED, 400)

    @app.errorhandler(db.DatabaseError)
    def database_unavailable(_error):
        # NFR-R3: database down -> clear message, the server keeps running.
        app.logger.exception("Database error")
        return error_response(messages.SERVICE_UNAVAILABLE, 503)

    @app.errorhandler(500)
    def internal_error(_error):
        return error_response(messages.UNEXPECTED_ERROR, 500)
