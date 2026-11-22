# Live Demo Script (Week 16/17)

Estimated time: 10–12 minutes. Each section names the member who presents it (see RESPONSIBILITIES.md).

## Before the demo (checklist)
- [ ] `mysql -u root -p -e "source schema.sql"` and `"source seed.sql"` (fresh demo data)
- [ ] `python run.py` started; wait for the log line `Model ... loaded`
- [ ] Browser open at http://127.0.0.1:5000
- [ ] Database backup taken (`mysqldump`, NFR-R2)
- [ ] Four test files ready on the desktop:

| File | How to get it | Purpose |
|---|---|---|
| `real_photo.jpg` | a photo taken with your own phone (< 5 MB) | expected **Real** |
| `ai_face.png` | an AI-generated face (e.g. from an image generator or thispersondoesnotexist.com) | expected **Fake** |
| `notes.pdf` (or any `.txt` renamed to `.png`) | any document | rejected: wrong type |
| `big_photo.jpg` | a photo larger than 5 MB (e.g. a high-resolution camera image) | rejected: too large |

> The model is not perfect (~92%). If an image gets an unexpected result, explain that the output is
> an estimate. This is exactly why the notice "not forensic proof" is shown.

## Screen order

| # | Screen / action | What to do | Expected result | SRS |
|---|---|---|---|---|
| 1 | Registration | Register `test_member` / `test@example.com` / `abc` | Error: password needs 8+ characters with letters and digits (shown by the browser before sending) | FR-02 |
| 2 | Registration | Register username `demo_user` with any new e-mail | "Username or email already exists" | FR-03 |
| 3 | Registration | Register `test_member` / `test@example.com` / `Test12345` | Redirect to Login, "Account created successfully" | FR-01 |
| 4 | Login | `test_member` / `wrongpass1` | "The username or password is incorrect. Please try again" | FR-05 |
| 5 | Login | `test_member` / `Test12345` | Image Upload screen | FR-04 |
| 6 | Upload | Click **Analyze** with no file | "Please select an image" | UC-3 |
| 7 | Upload | Choose `notes.pdf` | "Unsupported file type or size" (no analysis) | FR-10 |
| 8 | Upload | Choose `big_photo.jpg` | "Unsupported file type or size" | FR-09 |
| 9 | Upload → Results | Choose `real_photo.jpg`, Analyze | Spinner, then Results: preview, **Real**, confidence %, notice "estimate, not forensic proof" | FR-11..14 |
| 10 | Results | Upload another: `ai_face.png` | **Fake** with confidence % | FR-12, 13 |
| 11 | History | Click **History** | Both scans listed, newest first; click **View details** | FR-18 |
| 12 | Access control | Note a scan URL (e.g. `/results/5`), log out, log in as `demo_user` / `Demo12345`, open that URL | "Access denied" (403) | FR-19 |
| 13 | History | As `demo_user`, open History | 3 seeded scans; `blurry_selfie.jpg` (55.40%) shows **Uncertain** | FR-15 |
| 14 | Admin access | As `demo_user`, type `/admin/dashboard` | "Access denied" | FR-21 |
| 15 | Logout | Click **Logout**, then press Back / open `/upload` | Sent to Login | FR-07 |
| 16 | Admin dashboard | Log in as `admin` / `Admin12345` | Dashboard: total users, total scans, Real, Fake, average confidence | FR-20, 22, 23 |
| 17 | Empty state (optional) | Re-run `schema.sql` only, create admin with `python -m scripts.create_admin`, log in | Zeros and "No data yet" | UC-6 |
| 18 | Code + tests | Run `pytest` in the terminal | All tests pass | – |

## Talking points per member
- **Member A (Frontend UI):** upload screen, client-side checks, loading spinner, results colours, responsive layout.
- **Member B (Admin + communication):** `fetch()` + JSON for analysis and statistics, CSRF header, dashboard cards.
- **Member C (Backend routes/auth):** routes, `login_required(role)`, sessions + 30-minute timeout, password hashing.
- **Member D (Database):** `schema.sql`, why `label` is binary, parameterized SQL, aggregate query.
- **Member E (AI):** model choice, loaded once, label map, `predict_image`, `classify_confidence` and the 60% rule.
- **Member F (Docs + testing):** traceability (test names include FR/UC IDs), boundary tests 59.99/60.00, fake model vs. real-model test.
