# Individual Responsibilities

Fill in the names below. Each member should be able to explain their modules in the live demo.

| Member | Name | Role | Main files | Key functions | Tests to explain |
|---|---|---|---|---|---|
| A | _(name)_ | Frontend – main UI (upload page, Real/Fake + confidence display) | `templates/base.html`, `upload.html`, `result.html`, `history.html`, `login.html`, `register.html`, `static/css/style.css`, `static/js/upload.js`, `static/js/validation.js` | `checkFile()` (JS), preview + loading indicator | UI checks in `test_scan.py` (result page, XSS) |
| B | _(name)_ | Frontend – admin dashboard + frontend-backend communication | `templates/admin_dashboard.html`, `static/js/dashboard.js`, `fetch()` part of `upload.js`, `routes/admin.py` | `fillCards()` (JS), `statistics()` endpoint | `test_admin.py` |
| C | _(name)_ | Backend – Flask routes, requests, authentication, sessions | `app/__init__.py`, `routes/auth.py`, `routes/scan.py`, `security.py`, `messages.py` | `start_session`, `enforce_session_timeout`, `login_required`, `analyze()` route | `test_auth.py` |
| D | _(name)_ | Backend – MySQL, user accounts, scan records, integration support | `schema.sql`, `seed.sql`, `db.py`, `services/auth_service.py`, `services/scan_service.py`, `services/stats_service.py`, `scripts/create_admin.py` | `register_user`, `save_scan`, `get_user_scans`, `get_scan_for_user`, `get_admin_statistics` | `test_history.py`, aggregates in `test_admin.py` |
| E | _(name)_ | AI integration – model, image processing, prediction + confidence | `services/detector.py`, `validators.py` (image part), `scripts/download_model.py`, model settings in `config.py` | `load_model`, `preprocess_image`, `predict_image`, `classify_confidence`, `validate_image` | `test_detector.py`, `test_model_integration.py` |
| F | _(name)_ | Documentation and testing | `README.md`, `docs/*.md`, `tests/conftest.py`, `pytest.ini`, SDD/STS | test fixtures (`FakeModel`, `make_user`, `make_scan`) | runs the whole suite in the demo |

## Function list (instructor requirement: at least 6 functions, excluding login/logout)

| # | Function | File | Purpose | SRS |
|---|---|---|---|---|
| 1 | `validate_registration` | `app/validators.py` | Check username, e-mail, password rules | FR-02 |
| 2 | `is_valid_email` | `app/validators.py` | E-mail format check | FR-02 |
| 3 | `is_strong_password` | `app/validators.py` | 8+ characters with letters and digits | FR-02 |
| 4 | `validate_image` | `app/validators.py` | Extension, MIME, size, real JPEG/PNG check | FR-09, FR-10 |
| 5 | `get_file_size` | `app/validators.py` | Upload size without loading it into memory | FR-09 |
| 6 | `hash_password` | `app/services/auth_service.py` | Salted scrypt hash | NFR-S2 |
| 7 | `verify_password` | `app/services/auth_service.py` | Compare password with stored hash | FR-04 |
| 8 | `username_or_email_exists` | `app/services/auth_service.py` | Duplicate account check | FR-03 |
| 9 | `register_user` | `app/services/auth_service.py` | Create a Registered User account | FR-01 |
| 10 | `load_model` | `app/services/detector.py` | Load the pretrained model once | NFR-P2 |
| 11 | `preprocess_image` | `app/services/detector.py` | Convert the image to RGB for the model | UC-4 |
| 12 | `predict_image` | `app/services/detector.py` | Run the model → Real/Fake + confidence | FR-11, FR-12 |
| 13 | `classify_confidence` | `app/services/detector.py` | Real / Fake / "Uncertain" (<60%) for display | FR-13, FR-15 |
| 14 | `save_uploaded_image` | `app/services/scan_service.py` | Store upload under a random safe name | NFR-S4 |
| 15 | `save_scan` | `app/services/scan_service.py` | Insert a completed scan | FR-17 |
| 16 | `analyze_upload` | `app/services/scan_service.py` | Full validate → save → predict → store flow | UC-3, UC-4 |
| 17 | `get_user_scans` | `app/services/scan_service.py` | Own scans, newest first | FR-18, FR-19 |
| 18 | `get_scan_for_user` | `app/services/scan_service.py` | One scan, only if owned | FR-18, FR-19 |
| 19 | `get_admin_statistics` | `app/services/stats_service.py` | Users, scans, Real/Fake, average | FR-22, FR-23 |
| 20 | `login_required` | `app/security.py` | Role-based page protection | NFR-S1, FR-21 |
| 21 | `enforce_session_timeout` | `app/security.py` | 30-minute inactivity timeout | NFR-S6 |
| 22 | `query_one` / `query_all` / `execute` | `app/db.py` | Parameterized SQL helpers | NFR-M1 |

(`authenticate_user`, `start_session` and the `login`/`logout` routes are login/logout functions and are **not** counted.)
