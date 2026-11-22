-- AI-Based Deepfake Image Detector - MySQL 8.x schema
-- Matches the SRS data dictionary (Tables 6.2 and 6.3).
-- Run with:  mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS deepfake_detector
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE deepfake_detector;

-- Drop in reverse order of dependencies so the script can be re-run.
DROP TABLE IF EXISTS scans;
DROP TABLE IF EXISTS users;

-- One row per account. Administrators are inserted directly (seed.sql or
-- scripts/create_admin.py); public registration always creates role 'user'.
CREATE TABLE users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(30)  NOT NULL UNIQUE,
    email         VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,              -- never the plain password (NFR-S2)
    role          ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    created_at    DATETIME NOT NULL
) ENGINE = InnoDB;

-- One row per successfully completed scan (FR-17).
-- label keeps the model's binary answer; "Uncertain" is only a display status
-- calculated from confidence < 60 (FR-15), so it is NOT stored here.
CREATE TABLE scans (
    scan_id    INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    image_name VARCHAR(255) NOT NULL,                 -- original file name (cleaned)
    image_path VARCHAR(500) NULL,                     -- random stored file name in uploads/
    label      ENUM('Real', 'Fake') NOT NULL,
    confidence DECIMAL(5, 2) NOT NULL,                -- percentage 0.00 - 100.00
    created_at DATETIME NOT NULL,
    CONSTRAINT fk_scans_user FOREIGN KEY (user_id) REFERENCES users (user_id)
        ON DELETE CASCADE,
    CONSTRAINT chk_confidence CHECK (confidence BETWEEN 0 AND 100),
    -- Speeds up "my scans, newest first" for 10,000+ rows (NFR-P5).
    INDEX idx_scans_user_date (user_id, created_at)
) ENGINE = InnoDB;
