-- SQLite copy of schema.sql, used ONLY by the automated tests.
-- SQLite has no ENUM type, so CHECK constraints enforce the same allowed values.

DROP TABLE IF EXISTS scans;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      VARCHAR(30)  NOT NULL UNIQUE,
    email         VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at    DATETIME NOT NULL
);

CREATE TABLE scans (
    scan_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    image_name VARCHAR(255) NOT NULL,
    image_path VARCHAR(500),
    label      TEXT NOT NULL CHECK (label IN ('Real', 'Fake')),
    confidence DECIMAL(5, 2) NOT NULL CHECK (confidence BETWEEN 0 AND 100),
    created_at DATETIME NOT NULL
);

CREATE INDEX idx_scans_user_date ON scans (user_id, created_at);
