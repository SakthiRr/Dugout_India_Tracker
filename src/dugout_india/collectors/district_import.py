"""Import a user-exported District JSON response as unreviewed raw evidence.

This does not connect to District, call its MCP endpoint, or infer sales.
Only use exports obtained through an authorised, permitted workflow.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = ROOT / "sql" / "schema.sql"
DEFAULT_DB = ROOT / "data" / "tracker.db"

FORBIDDEN_KEYS = {
    "authorization", "access_token", "refresh_token", "id_token",
    "otp", "password", "cookie", "set-cookie",
}


def reject_credentials(value, path="$") -> None:
    """Fail closed rather than persist credentials or authentication material."""
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower().replace("-", "_") in FORBIDDEN_KEYS:
                raise ValueError(f"Sensitive field is not accepted in import: {path}.{key}")
            reject_credentials(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_credentials(child, f"{path}[{index}]")


def import_payload(
    input_path: str | Path,
    database_path: str | Path = DEFAULT_DB,
    captured_at: str | None = None,
    source_note: str | None = None,
) -> dict:
    input_path = Path(input_path)
    database_path = Path(database_path)
    raw_bytes = input_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    reject_credentials(payload)

    canonical_json = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
    observed_at = captured_at or datetime.now(timezone.utc).isoformat()

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(SCHEMA.read_text(encoding="utf-8"))
        connection.execute(
            """INSERT OR IGNORE INTO platforms
               (platform_code, platform_name, platform_type, base_url, notes)
               VALUES ('district', 'District', 'booking_platform',
                       'https://www.district.in',
                       'Raw imports only until an approved integration is available.')"""
        )
        platform_id = connection.execute(
            "SELECT platform_id FROM platforms WHERE platform_code = 'district'"
        ).fetchone()[0]
        cursor = connection.execute(
            """INSERT INTO collection_runs
               (platform_id, collector_name, started_at, finished_at, status, error_summary)
               VALUES (?, 'district_raw_import', ?, ?, 'imported_unreviewed',
                       'Raw payload stored; no normalized booking or sales data inferred.')""",
            (platform_id, observed_at, observed_at),
        )
        run_id = cursor.lastrowid
        cursor = connection.execute(
            """INSERT OR IGNORE INTO raw_source_payloads
               (run_id, platform_id, captured_at, payload_sha256, source_note, payload_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (run_id, platform_id, observed_at, digest, source_note, canonical_json),
        )
        inserted = cursor.rowcount == 1
        if not inserted:
            connection.execute("DELETE FROM collection_runs WHERE run_id = ?", (run_id,))
            payload_id = connection.execute(
                "SELECT payload_id FROM raw_source_payloads WHERE payload_sha256 = ?",
                (digest,),
            ).fetchone()[0]
        else:
            payload_id = cursor.lastrowid
        connection.commit()

    return {
        "status": "imported_unreviewed" if inserted else "duplicate_ignored",
        "payload_id": payload_id,
        "sha256": digest,
        "captured_at": observed_at,
        "normalized_records_created": 0,
        "sales_inferred": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Import an authorised District JSON export as raw evidence.")
    parser.add_argument("--input", required=True, help="Path to a JSON export file")
    parser.add_argument("--database", default=str(DEFAULT_DB))
    parser.add_argument("--captured-at", help="ISO-8601 capture time; defaults to current UTC")
    parser.add_argument("--source-note", help="Non-sensitive note describing how the export was obtained")
    args = parser.parse_args()
    result = import_payload(args.input, args.database, args.captured_at, args.source_note)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
