# Design Decisions

Short explanations of *why* the system is built this way, so every team member can answer
questions in the live demo.

## 1. Why a pretrained model (no training)?
Training a deepfake detector needs a very large labelled dataset, a GPU and weeks of work, which are
outside a one-semester course with no budget (SRS 2.5). We reuse
`prithivMLmods/Deep-Fake-Detector-v2-Model` from Hugging Face:
- free and open source (Apache-2.0 licence),
- a Vision Transformer (ViT) image classifier with two labels, `Realism` and `Deepfake`
  (about 92% accuracy reported by its author),
- runs on an ordinary CPU in under a second per image.

We translate its labels into ours with `MODEL_LABEL_MAP` in `config.py`. To use another model we only
change `MODEL_NAME` and that map (NFR-M4).

## 2. Why Flask?
- Python is required to run the AI model, so a Python web framework avoids a second language on the server.
- Flask is small and simple: one function per page, easy to read and to explain.
- It comes with sessions, templates (Jinja2, which escapes output against XSS) and file upload helpers.

## 3. Why MySQL (and no ORM)?
- The SRS specifies MySQL, and our data is naturally two related tables: `users` 1 → 0..* `scans`.
- The admin statistics are one SQL query using `COUNT`, `SUM` and `AVG`, so the database does the
  counting instead of Python (fast even with 10,000 scans, NFR-P5).
- We write plain SQL in one module (`db.py`) instead of an ORM. With only two tables, an ORM would
  add a large library and hide the SQL that we want to show and explain.
- Every query uses **parameters** (`%s`), never string concatenation, which prevents SQL injection.

## 4. Why is the model loaded only once?
Loading the model reads ~350 MB from disk and takes several seconds. If we loaded it on every upload,
each analysis would be far too slow. `create_app()` loads it once at start-up and stores it in
`app.extensions["detector"]`, and every request reuses it (NFR-P2). One analysis then takes about
0.3–1 s. A lock makes requests take turns using the model. This is simple and safe, and 5
users at the same time still get results within 10 s (NFR-P1, NFR-P3).

If the model cannot be loaded (for example, no internet on the first run), the website still starts.
Uploads then show "Analysis failed. Please try again" instead of crashing (NFR-R3).

## 5. Why is "Uncertain" display-only?
The model always answers with one of two labels and a score. "Uncertain" is **our** rule for showing
low-confidence results (below 60%) honestly. It is not a third answer from the model. Therefore:
- the database stores only the model's real answer: `label ENUM('Real','Fake')` (FR-17),
- `classify_confidence()` decides what to show every time a scan is displayed (FR-15),
- if the team changes the threshold in `config.py`, old scans are shown with the new rule
  automatically and no data needs to change,
- the dashboard's Real/Fake counts still add up to the total number of scans.

The confidence is rounded to 2 decimals before the check, the same as the `DECIMAL(5,2)` column,
so the page and the database always agree (59.99 → Uncertain, 60.00 → Real/Fake).

## 6. Why does the upload use JavaScript `fetch()` with JSON?
The browser stays on the upload page while the model works, so we can show a loading indicator and
display errors next to the form without reloading. The server answers in JSON (`/api/analyze`), and
on success the browser opens the Results page. The admin dashboard loads its numbers the same way.

## 7. Security measures

| Threat | Protection | Where |
|---|---|---|
| Stolen passwords | Passwords stored only as salted **scrypt hashes** (Werkzeug) | `auth_service.hash_password` |
| SQL injection | Parameterized queries only | `db.py` |
| XSS (malicious text shown on a page) | Jinja2 auto-escaping; JavaScript uses `textContent`, never `innerHTML` | templates, `static/js` |
| CSRF (another site submits forms as you) | CSRF token on every POST (Flask-WTF); logout is POST; cookie `SameSite=Lax` | `__init__.py`, templates |
| Harmful uploads | Extension + MIME type + size check, **and Pillow must open it as a real JPEG/PNG** | `validators.validate_image` |
| Path tricks with file names | Stored under a random `uuid` name; the original name is cleaned and used only for display | `scan_service.save_uploaded_image` |
| Seeing other users' data | Every scan query checks the owner; 403 "Access denied" otherwise | `scan_service.get_scan_for_user` |
| Non-admins seeing statistics | `@login_required("admin")` on page and API | `routes/admin.py` |
| Forgotten open sessions | 30-minute inactivity timeout; session cleared on login and logout | `security.py` |
| Revealing which part of a login is wrong | The same message for an unknown user and a wrong password | `auth_service.authenticate_user` |
| Stack traces shown to users | `debug=False` and friendly error pages for 403/404/413/500/503 | `run.py`, `__init__.py` |
| Secrets in source code | `SECRET_KEY` and the DB password are kept in `.env`, which Git ignores | `config.py`, `.gitignore` |
| Clickjacking / MIME sniffing | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` | `security.add_security_headers` |

## 8. Why an SQLite database in the tests?
Automated tests must be fast, repeatable, and runnable on any team member's laptop without setting up
MySQL. `db.py` can also open an SQLite file (only when `DB_ENGINE = "sqlite"`, which only
`TestConfig` uses). The services do not know which database they use. The real application always
runs on MySQL.

## 9. Assumptions we made (not specified in the SRS)
- Username: 3–30 characters, letters/digits/underscore only (30 = column size).
- Usernames and e-mails are unique regardless of upper/lower case.
- Dashboard "total users" counts Registered Users only, not administrators.
- Uploaded images are kept in `uploads/` so the result page can show a preview; the database stores the random file name in `image_path`.
- An administrator cannot upload images; a Registered User cannot open the dashboard (separate roles as in SRS Table 2.1).
