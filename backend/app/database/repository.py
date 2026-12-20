
"""Database repository functions using parameterized SQLite queries."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from app.database.sqlite import get_connection


def ping_database(db_path: Path) -> tuple[float, int]:
    """Verify SQLite connectivity and return (latency_ms, intake_record_count)."""
    started = time.perf_counter()

    with get_connection(db_path) as conn:
        conn.execute("SELECT 1;").fetchone()
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM intake_records;"
        ).fetchone()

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


def list_recent_url_scans(
    db_path: Path,
    limit: int = 10,
) -> list[dict[str, Any]]:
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


def insert_email_scan_result(
    db_path: Path,
    *,
    scan_id: str,
    filename: str,
    sender: str,
    reply_to: str | None,
    subject: str,
    risk_score: int,
    risk_level: str,
    analysis_json: str,
    created_at: str,
) -> None:
    """Persist a complete Stage 5 email analysis result."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO email_scan_results (
                scan_id, filename, sender, reply_to, subject,
                risk_score, risk_level, analysis_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                filename,
                sender,
                reply_to,
                subject,
                risk_score,
                risk_level,
                analysis_json,
                created_at,
            ),
        )
        conn.commit()


def list_recent_email_scans(
    db_path: Path,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Return recent email scans, including their complete analysis."""
    bounded_limit = max(1, min(limit, 50))

    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT scan_id, filename, sender, reply_to, subject,
                   risk_score, risk_level, analysis_json, created_at
            FROM email_scan_results
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (bounded_limit,),
        ).fetchall()

    results = []

    for row in rows:
        item = dict(row)
        item["analysis"] = json.loads(item.pop("analysis_json"))
        results.append(item)

    return results


def insert_file_scan_result(
    db_path: Path,
    *,
    scan_id: str,
    intake_id: str,
    filename: str,
    sha256: str,
    byte_size: int,
    detected_type: str,
    signature_valid: bool,
    risk_score: int,
    risk_level: str,
    analysis_json: str,
    created_at: str,
) -> None:
    """Persist complete Stage 3 and Stage 4 file analysis results."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO file_scan_results (
                scan_id, intake_id, filename, sha256, byte_size,
                detected_type, signature_valid, risk_score,
                risk_level, analysis_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                intake_id,
                filename,
                sha256,
                byte_size,
                detected_type,
                int(signature_valid),
                risk_score,
                risk_level,
                analysis_json,
                created_at,
            ),
        )
        conn.commit()


def list_recent_file_scans(
    db_path: Path,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Return recent file scans, including their complete analysis."""
    bounded_limit = max(1, min(limit, 50))

    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT scan_id, intake_id, filename, sha256, byte_size,
                   detected_type, signature_valid, risk_score,
                   risk_level, analysis_json, created_at
            FROM file_scan_results
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (bounded_limit,),
        ).fetchall()

    results = []

    for row in rows:
        item = dict(row)
        item["signature_valid"] = bool(item["signature_valid"])
        item["analysis"] = json.loads(item.pop("analysis_json"))
        results.append(item)

    return results


def list_recent_scan_history(
    db_path: Path,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Combine URL, file, and email scans into one newest-first history."""
    bounded_limit = max(1, min(limit, 50))

    url_verdict_levels = {
        "high_phishing_risk": "high",
        "suspicious": "medium",
        "low_predicted_risk": "low",
    }

    history: list[dict[str, Any]] = []

    for row in list_recent_url_scans(db_path, limit=bounded_limit):
        history.append(
            {
                "scan_id": row["scan_id"],
                "scan_type": "url",
                "target_label": row["hostname"],
                "risk_score": row["risk_score"],
                "risk_level": url_verdict_levels[row["verdict"]],
                "created_at": row["created_at"],
                "verdict": row["verdict"],
                "sender": None,
            }
        )

    for row in list_recent_file_scans(db_path, limit=bounded_limit):
        history.append(
            {
                "scan_id": row["scan_id"],
                "scan_type": "file",
                "target_label": row["filename"],
                "risk_score": row["risk_score"],
                "risk_level": row["risk_level"],
                "created_at": row["created_at"],
                "verdict": None,
                "sender": None,
            }
        )

    for row in list_recent_email_scans(db_path, limit=bounded_limit):
        history.append(
            {
                "scan_id": row["scan_id"],
                "scan_type": "email",
                "target_label": row["subject"] or row["filename"],
                "risk_score": row["risk_score"],
                "risk_level": row["risk_level"],
                "created_at": row["created_at"],
                "verdict": None,
                "sender": row["sender"],
            }
        )

    history.sort(
        key=lambda item: item["created_at"],
        reverse=True,
    )

    return history[:bounded_limit]
