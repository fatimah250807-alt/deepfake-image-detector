# API and Endpoints

Base URL (local): `http://127.0.0.1:5000`

All pages use a session cookie after login. Every `POST` needs a **CSRF token**: HTML forms send
it in a hidden field `csrf_token`; JavaScript sends it in the header `X-CSRFToken` (read from
`<meta name="csrf-token">` in every page).

## Summary

| Method | Path | Who | Returns | Use case |
|---|---|---|---|---|
| GET | `/` | anyone | redirect (Login, Upload, or Dashboard) | – |
| GET, POST | `/register` | Guest | HTML | UC-1 |
| GET, POST | `/login` | Guest | HTML | UC-2 |
| POST | `/logout` | logged in | redirect to `/login` | UC-7 |
| GET | `/upload` | User | HTML | UC-3 |
| POST | `/api/analyze` | User | JSON | UC-3 + UC-4 |
| GET | `/results/<scan_id>` | User (owner) | HTML | UC-4, UC-5 |
| GET | `/results/<scan_id>/image` | User (owner) | image file | UC-4 |
| GET | `/history` | User | HTML | UC-5 |
| GET | `/admin/dashboard` | Admin | HTML | UC-6 |
| GET | `/api/admin/statistics` | Admin | JSON | UC-6 |

## Access rules

| Situation | HTML page | JSON (`/api/...`) |
|---|---|---|
| Guest opens a protected page | 302 redirect to `/login` | `401 {"error": "Please log in to continue."}` |
| Wrong role (user opens admin page, admin opens user page) | `403` page "Access denied" | `403 {"error": "Access denied"}` |
| Another user's scan | `403` page "Access denied" | – |
| Session idle more than 30 minutes | session ended, redirect to `/login` | 401 |

## Forms

### POST `/register`
Form fields: `username`, `email`, `password`, `csrf_token`

| Result | Status | What happens |
|---|---|---|
| Success | 302 → `/login` | message "Account created successfully. Please log in." |
| Missing or invalid field | 400 | form shown again with messages, e.g. "Please enter a valid e-mail address." |
| Username or e-mail taken | 400 | "Username or email already exists" |

Rules: username 3–30 characters (letters, digits, `_`); valid e-mail of up to 100 characters;
password of at least 8 characters with letters and digits.

### POST `/login`
Form fields: `username`, `password`, `csrf_token`

| Result | Status | What happens |
|---|---|---|
| User | 302 → `/upload` | session started |
| Administrator | 302 → `/admin/dashboard` | session started |
| Wrong or blank credentials | 401 | "The username or password is incorrect. Please try again" |

## JSON endpoints

### POST `/api/analyze`
`multipart/form-data` with one file field: `image`. Header: `X-CSRFToken`.

**201 Created**
```json
{
  "scan_id": 12,
  "label": "Fake",
  "confidence": 93.12,
  "display_label": "Fake",
  "result_url": "/results/12"
}
```
`label` is what the model said and what is stored (always `Real` or `Fake`).
`display_label` is what the user sees: `Uncertain` when `confidence < 60`.

**Errors**

| Status | Body | Cause |
|---|---|---|
| 400 | `{"error": "Please select an image"}` | no file sent |
| 400 | `{"error": "Unsupported file type or size"}` | not JPEG/PNG, wrong MIME type, empty, over 5 MB, or not a real image |
| 413 | `{"error": "Unsupported file type or size"}` | request body larger than the upload limit |
| 500 | `{"error": "Analysis failed. Please try again"}` | model not loaded or crashed; nothing saved |
| 503 | `{"error": "The service is temporarily unavailable. Please try again later."}` | database unavailable |

### GET `/api/admin/statistics`
**200 OK**
```json
{
  "total_users": 2,
  "total_scans": 3,
  "real_count": 1,
  "fake_count": 2,
  "average_confidence": 75.17,
  "has_data": true,
  "message": null
}
```
With no scans: counts are `0`, `average_confidence` is `null`, and `message` is `"No data yet"`.
`total_users` counts Registered Users only (administrators are not included).

## Postman quick test

1. `GET /login` and copy the `csrf-token` value from the page's `<meta>` tag (Postman keeps the cookie).
   Or set `WTF_CSRF_ENABLED = False` in a local test config only. Never turn it off in the real app.
2. `POST /login` with form-data `username`, `password`, `csrf_token`.
3. `POST /api/analyze` with form-data `image` (type *File*) and header `X-CSRFToken`.
4. Log in as `admin` and call `GET /api/admin/statistics`.
