"""Authorized offline JSON import adapter.

This adapter archives source exports as unreviewed evidence only. It performs
no network access and creates no normalized showtime, seat, price or sales rows.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dugout_india.collectors.adapter import CollectionRequest
from dugout_india.collectors.result import CollectionResult

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = ROOT / "sql" / "schema.sql"
FORBIDDEN_KEYS = {
    "authorization", "access_token", "refresh_token", "id_token",
    "otp", "password", "cookie", "set_cookie",
}


def reject_credentials(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower().replace("-", "_")
            if normalized in FORBIDDEN_KEYS:
                raise ValueError(f"Sensitive field rejected: {path}.{key}")
            reject_credentials(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_credentials(child, f"{path}[{index}]")


class ManualJsonImportAdapter:
    source_code = "manual_import"

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    def collect(self, request: CollectionRequest) -> CollectionResult:
        metadata = request.metadata or {}
        input_value = metadata.get("input_path")
        if not input_value:
            raise ValueError("request.metadata.input_path is required")
        input_path = Path(str(input_value))
        raw = input_path.read_bytes()
        payload = json.loads(raw.decode("utf-8"))
        reject_credentials(payload)

        canonical = json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        captured_at = str(
            metadata.get("source_observed_at")
            or datetime.now(timezone.utc).isoformat()
        )
        note = str(metadata.get("source_note") or "Authorised manual JSON export")
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.database_path) as connection:
            connection.executescript(SCHEMA.read_text(encoding="utf-8"))
            connection.execute(
                """INSERT OR IGNORE INTO platforms
                   (platform_code, platform_name, platform_type, notes)
                   VALUES ('manual_import', 'Authorized manual import',
                           'manual_import',
                           'Raw evidence only; source and fields require review.')"""
            )
            platform_id = connection.execute(
                "SELECT platform_id FROM platforms WHERE platform_code = 'manual_import'"
            ).fetchone()[0]
            cursor = connection.execute(
                """INSERT INTO collection_runs
                   (platform_id, collector_name, started_at, finished_at,
                    status, error_summary)
                   VALUES (?, 'manual_json_adapter', ?, ?, 'imported_unreviewed',
                           'Raw payload archived; no normalized data or sales inferred.')""",
                (platform_id, captured_at, captured_at),
            )
            run_id = cursor.lastrowid
            cursor = connection.execute(
                """INSERT OR IGNORE INTO raw_source_payloads
                   (run_id, platform_id, captured_at, payload_sha256,
                    source_note, payload_json)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (run_id, platform_id, captured_at, digest, note, canonical),
            )
            inserted = cursor.rowcount == 1
            if not inserted:
                connection.execute(
                    "DELETE FROM collection_runs WHERE run_id = ?", (run_id,)
                )
                payload_id = connection.execute(
                    "SELECT payload_id FROM raw_source_payloads WHERE payload_sha256 = ?",
                    (digest,),
                ).fetchone()[0]
            else:
                payload_id = cursor.lastrowid
            connection.commit()

        return CollectionResult.create(
            source_code=self.source_code,
            status="partial",
            scope={
                "movie": request.movie_title,
                "language": request.language,
                "collection_date": request.collection_date,
                "region": request.region,
                "purpose": "raw_import_only",
                "normalized_records_created": 0,
                "payload_id": payload_id,
                "payload_sha256": digest,
                "import_status": "imported_unreviewed" if inserted else "duplicate_ignored",
            },
            observed_at=captured_at,
            evidence="Authorized JSON export archived as unreviewed raw evidence; no sales inferred.",
        )
