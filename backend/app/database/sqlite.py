"""SQLite and PostgreSQL connection management and schema initialization."""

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
CREATE INDEX IF NOT EXISTS idx_intake_records_created_at ON intake_records (created_at DESC);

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
CREATE INDEX IF NOT EXISTS idx_url_scan_results_created_at ON url_scan_results (created_at DESC);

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
CREATE INDEX IF NOT EXISTS idx_email_scan_results_created_at ON email_scan_results (created_at DESC);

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
CREATE INDEX IF NOT EXISTS idx_file_scan_results_created_at ON file_scan_results (created_at DESC);
"""


def _is_postgres(db_path: Path | str) -> bool:
    return str(db_path).startswith(("postgres://", "postgresql://"))


class PostgresConnection:
    """Small adapter preserving the repository's SQLite-style execute calls."""

    def __init__(self, connection):
        self.connection = connection

    def execute(self, query: str, parameters=()):
        return self.connection.execute(query.replace("?", "%s"), parameters)

    def commit(self) -> None:
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()


def init_database(db_path: Path | str) -> None:
    """Initialize the configured database schema."""
    if _is_postgres(db_path):
        import psycopg
        from psycopg.rows import dict_row

        database_url = str(db_path)
        if database_url.startswith("postgres://"):
            database_url = "postgresql://" + database_url[len("postgres://"):]

        with psycopg.connect(database_url, row_factory=dict_row) as connection:
            for statement in SCHEMA_SQL.split(";"):
                if statement.strip():
                    connection.execute(statement)
        return

    sqlite_path = Path(db_path)
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(sqlite_path, timeout=10.0) as connection:
        connection.execute("PRAGMA journal_mode=WAL;")
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.executescript(SCHEMA_SQL)


@contextmanager
def get_connection(db_path: Path | str) -> Iterator:
    """Open a short-lived connection with dictionary-compatible rows."""
    if _is_postgres(db_path):
        import psycopg
        from psycopg.rows import dict_row

        database_url = str(db_path)
        if database_url.startswith("postgres://"):
            database_url = "postgresql://" + database_url[len("postgres://"):]

        connection = psycopg.connect(database_url, row_factory=dict_row)
        try:
            yield PostgresConnection(connection)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return

    connection = sqlite3.connect(db_path, timeout=10.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON;")
    try:
        yield connection
    finally:
        connection.close()