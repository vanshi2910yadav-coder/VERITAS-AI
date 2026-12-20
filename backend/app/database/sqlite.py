
"""SQLite connection management and schema initialization."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS intake_records (
    id TEXT PRIMARY KEY,
    intake_type TEXT NOT NULL CHECK (intake_type IN ('url', 'file')),
    target_label TEXT NOT NULL,
    fingerprint_sha256 TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_intake_records_created_at
ON intake_records (created_at DESC);

CREATE TABLE IF NOT EXISTS url_scan_results (
    scan_id TEXT PRIMARY KEY,
    intake_id TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    hostname TEXT NOT NULL,
    predicted_label TEXT NOT NULL CHECK (predicted_label IN ('phishing', 'legitimate')),
    verdict TEXT NOT NULL,
    phishing_probability REAL NOT NULL,
    model_confidence REAL NOT NULL,
    risk_score REAL NOT NULL,
    model_version TEXT NOT NULL,
    signals_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (intake_id) REFERENCES intake_records (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_url_scan_results_created_at
ON url_scan_results (created_at DESC);

CREATE TABLE IF NOT EXISTS email_scan_results (
    scan_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    sender TEXT NOT NULL,
    reply_to TEXT,
    subject TEXT NOT NULL,
    risk_score INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level TEXT NOT NULL CHECK (risk_level IN ('low', 'medium', 'high')),
    analysis_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_email_scan_results_created_at
ON email_scan_results (created_at DESC);

CREATE TABLE IF NOT EXISTS file_scan_results (
    scan_id TEXT PRIMARY KEY,
    intake_id TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    byte_size INTEGER NOT NULL CHECK (byte_size > 0),
    detected_type TEXT NOT NULL,
    signature_valid INTEGER NOT NULL CHECK (signature_valid IN (0, 1)),
    risk_score INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level TEXT NOT NULL CHECK (risk_level IN ('low', 'medium', 'high')),
    analysis_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (intake_id) REFERENCES intake_records (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_file_scan_results_created_at
ON file_scan_results (created_at DESC);
"""


def init_database(db_path: Path) -> None:
    """Create parent directory, enable WAL mode, and ensure tables exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.executescript(SCHEMA_SQL)
        conn.commit()


@contextmanager
def get_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open a short-lived SQLite connection with foreign keys enabled."""
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON;")

    try:
        yield conn
    finally:
        conn.close()
