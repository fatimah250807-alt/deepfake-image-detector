# AI-Based Deepfake Image Detector

CSC 305 Software Engineering, Imam Abdulrahman Bin Faisal University, Semester 1, 2026/2027.

A web application where a registered user uploads an image (JPEG or PNG, up to 5 MB) and gets a
**Real / Fake** prediction with a **confidence percentage** from a pretrained AI model. Results are
saved in MySQL, users can see their own scan history, and an administrator sees usage statistics.

> The result is an **estimate, not forensic proof**. The model can be wrong.

## Features

| Feature | Use case | Requirements |
|---|---|---|
| Register an account (username, e-mail, password) | UC-1 | FR-01..FR-03 |
| Log in, session kept between pages, 30-minute inactivity timeout | UC-2 | FR-04..FR-06, NFR-S6 |
| Upload one JPEG/PNG image (max 5 MB) with validation | UC-3 | FR-08..FR-10 |
| AI analysis: Real / Fake + confidence; below 60% shown as "Uncertain" | UC-4 | FR-11..FR-17 |
| Scan history (own scans only, newest first, view details) | UC-5 | FR-18, FR-19 |
| Admin dashboard: total users, total scans, Real/Fake counts, average confidence | UC-6 | FR-20..FR-23 |
| Log out | UC-7 | FR-07 |

## Architecture

```mermaid
flowchart LR
    B["Browser<br/>HTML + CSS + JavaScript"] -- "HTTP: forms, fetch() JSON" --> R
    subgraph Flask backend
        R["routes/<br/>auth.py, scan.py, admin.py"] --> S["services/<br/>auth, scan, stats, detector"]
        S --> V["validators.py"]
        S --> D["db.py<br/>(only place with SQL)"]
        S --> M["Pretrained ViT model<br/>(loaded once at start)"]
    end
    D --> DB[("MySQL<br/>users, scans")]
    S --> F[("uploads/ folder<br/>random file names")]
```

Layers (NFR-M1): **routes** read the request and choose the page (thin), **services** contain the
logic, **db.py** is the only module that talks to MySQL, **detector.py** is the only module that
knows about the AI model. Configuration lives in one file: `app/config.py` (NFR-M3).

## Setup (Windows, first time)

Requirements: Python 3.11+ (tested on 3.13), MySQL Server 8.x, about 2 GB of free disk space, internet for the first model download.

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate

# 2. Install PyTorch (CPU build, smaller download), then the other packages
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# 3. Create your .env file and edit it (MySQL password + a random SECRET_KEY)
copy .env.example .env              # macOS/Linux: cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # paste result as SECRET_KEY

# 4. Create the database and the demo data (asks for your MySQL password)
mysql -u root -p -e "source schema.sql"
mysql -u root -p -e "source seed.sql"
#    (or open both files in MySQL Workbench and run them)

# 5. Download the AI model once (~350 MB)
python -m scripts.download_model
```

If `mysql` is not recognised, use the full path, for example
`"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"`.

### Demo accounts (from `seed.sql`, demo only)

| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `Admin12345` |
| Registered User | `demo_user` | `Demo12345` |

To create an administrator with your own password: `python -m scripts.create_admin`.
Administrators are never created through the registration page.

## Run

```powershell
.venv\Scripts\Activate.ps1
python run.py
```
Open http://127.0.0.1:5000. The first start takes a few seconds while the model loads.

## Test

```powershell
pytest              # 85 fast tests (fake model, temporary SQLite database)
pytest -m slow      # 1 test with the real AI model (needs step 5 of setup)
```
The fast tests use a temporary SQLite database through the same `db.py` functions, so no MySQL
server or model is needed to run them. The real system always uses MySQL.

For Postman, see the request examples in [docs/API.md](docs/API.md).

## Project structure

```
app/
  __init__.py          app factory: config, CSRF, routes, error pages, loads model once
  config.py            ALL configurable values (threshold, max size, timeout, model name...)
  db.py                the only database module (parameterized SQL)
  validators.py        registration and image validation
  security.py          login_required(role), session timeout, security headers
  messages.py          exact user messages from the SRS
  routes/              auth.py (UC-1, 2, 7)  scan.py (UC-3, 4, 5)  admin.py (UC-6)
  services/            auth_service.py  detector.py  scan_service.py  stats_service.py
  templates/           6 screens + base layout + error page
  static/css, static/js
scripts/               download_model.py, create_admin.py
tests/                 Pytest suite (named after FR / UC IDs)
docs/                  API.md, DESIGN_DECISIONS.md, DEMO_SCRIPT.md, RESPONSIBILITIES.md, SRS
schema.sql, seed.sql   MySQL schema and demo data
run.py                 starts the server
```

## Operations

- **HTTPS (NFR-S5):** when deployed outside the development computer, put the app behind a web
  server with an HTTPS certificate (for example Nginx + Let's Encrypt) and set
  `SESSION_COOKIE_SECURE=true` in `.env`. The local demo uses HTTP.
- **Weekly backup (NFR-R2):** run once a week and before the final demo:
  `mysqldump -u root -p deepfake_detector > backup_YYYY-MM-DD.sql`
  (restore with `mysql -u root -p deepfake_detector -e "source backup_YYYY-MM-DD.sql"`).
  Also copy the `uploads/` folder.

## Known limitations

- The model's accuracy (~92% reported by its author) is not under our control; results can be wrong,
  especially for small, edited, or heavily compressed images.
- Only images are supported (no video or audio), and only JPEG and PNG.
- Analysis runs on the CPU; one image is analysed at a time (the others wait a moment), which keeps
  5 simultaneous users well within 10 seconds.
- `run.py` uses Flask's built-in server, which is fine for the course demo. A real deployment would
  use a production server (for example Waitress or Gunicorn) behind HTTPS.
- Demo scans in `seed.sql` have no image file, so their result page shows "Image preview not available".
- No password reset, e-mail verification or profile editing (not in the agreed scope).
