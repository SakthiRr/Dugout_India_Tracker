"""Convert an authorised exported seat-map JSON envelope into Dugout history.

Expected input:
{
  "show": {"movie": "...", "city": "...", "venue": "...", "starts_at": "..."},
  "seat_map": {
    "platform": "district",
    "show_id": "provider-session-id",
    "fetched_at": "2026-12-16T12:00:00+05:30",
    "rows": [{"label": "A", "seats": [
      {"number": "1", "status": "available", "area_code": "CLUB", "price": 210.98}
    ]}]
  }
}

This is an offline importer. It makes no network requests and does not establish
that the export was authorised; the operator must use a permitted export route.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from dugout_india.collectors.seatmap_history import (
    build_seat_snapshot,
    persist_seat_snapshot,
)

FORBIDDEN_KEYS = {
    "authorization", "access_token", "refresh_token", "id_token",
    "otp", "password", "cookie", "set-cookie",
}


def reject_credentials(value: Any, path: str = "$") -> None:
    """Reject common credentials before any input is persisted."""
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower().replace("-", "_")
            if normalized in FORBIDDEN_KEYS:
                raise ValueError(f"credential-like field rejected at {path}.{key}")
            reject_credentials(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_credentials(child, f"{path}[{index}]")


def import_seatmap(
    input_path: str | Path,
    *,
    data_dir: str | Path = "data",
    captured_at: str | None = None,
    source_note: str | None = None,
) -> dict[str, Any]:
    path = Path(input_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    reject_credentials(payload)

    show = payload.get("show")
    seat_map = payload.get("seat_map")
    if not isinstance(show, dict) or not isinstance(seat_map, dict):
        raise ValueError("input must contain object fields 'show' and 'seat_map'")

    snapshot = build_seat_snapshot(show, seat_map, captured_at=captured_at)
    snapshot["provenance"] = {
        "import_mode": "offline_json",
        "source_note": source_note or "",
        "authorisation_verified_by_importer": False,
    }
    saved = persist_seat_snapshot(snapshot, data_dir)
    return {
        "status": "snapshot_saved",
        "platform": snapshot["platform"],
        "show_id": snapshot["show_id"],
        "captured_at": snapshot["captured_at"],
        "summary": snapshot["summary"],
        **saved,
        "paid_sales_verified": False,
        "note": "Seat states are observations; this import does not prove paid transactions.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import a permitted exported seat-map JSON file into Dugout history."
    )
    parser.add_argument("--input", required=True, help="JSON envelope containing show and seat_map")
    parser.add_argument("--data-dir", default="data", help="Snapshot output directory")
    parser.add_argument("--captured-at", help="Override capture timestamp (ISO-8601)")
    parser.add_argument("--source-note", default="", help="Non-sensitive note about export provenance")
    args = parser.parse_args()
    result = import_seatmap(
        args.input,
        data_dir=args.data_dir,
        captured_at=args.captured_at,
        source_note=args.source_note,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
