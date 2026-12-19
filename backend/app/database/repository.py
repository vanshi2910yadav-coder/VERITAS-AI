"""Database repository functions using parameterized SQLite queries."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from app.database.sqlite import get_connection


def ping_database(db_path: Path) -> tuple[float, int]:
    """Verify SQLite connectivity and return (latency_ms, intake_record_count)."""
    started = time.perf_counter()
    with get_connection(db_path) as conn:
        conn.execute("SELECT 1;").fetchone()
        row = conn.execute("SELECT COUNT(*) AS total FROM intake_records;").fetchone()
    latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
    total = int(row["total"]) if row is not None else 0
    return latency_ms, total


def insert_intake_record(
    db_path: Path,
    *,
    record_id: str,
    intake_type: str,
    target_label: str,
    fingerprint_sha256: str,
    metadata_json: str,
    status: str,
    created_at: str,
) -> None:
    """Persist a validated URL or file intake record."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO intake_records (
                id, intake_type, target_label, fingerprint_sha256,
                metadata_json, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                intake_type,
                target_label,
                fingerprint_sha256,
                metadata_json,
                status,
                created_at,
            ),
        )
        conn.commit()


def insert_url_scan_result(
    db_path: Path,
    *,
    scan_id: str,
    intake_id: str,
    canonical_url: str,
    hostname: str,
    predicted_label: str,
    verdict: str,
    phishing_probability: float,
    model_confidence: float,
    risk_score: float,
    model_version: str,
    signals_json: str,
    created_at: str,
) -> None:
    """Persist a Stage 2 ML phishing URL prediction linked to an intake record."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO url_scan_results (
                scan_id, intake_id, canonical_url, hostname,
                predicted_label, verdict, phishing_probability,
                model_confidence, risk_score, model_version,
                signals_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                intake_id,
                canonical_url,
                hostname,
                predicted_label,
                verdict,
                phishing_probability,
                model_confidence,
                risk_score,
                model_version,
                signals_json,
                created_at,
            ),
        )
        conn.commit()


def list_recent_url_scans(db_path: Path, limit: int = 10) -> list[dict[str, Any]]:
    """Return recent URL ML scan results ordered newest-first."""
    bounded_limit = max(1, min(limit, 50))
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT scan_id, intake_id, canonical_url, hostname,
                   predicted_label, verdict, phishing_probability,
                   model_confidence, risk_score, model_version, created_at
            FROM url_scan_results
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (bounded_limit,),
        ).fetchall()
    return [dict(row) for row in rows]
