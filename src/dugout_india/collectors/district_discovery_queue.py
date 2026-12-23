"""Normalize a District movie-showtimes discovery export into a seat-map queue.

This is an offline transformation. It does not call District or fetch seat maps.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _session_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("sessions")
    if isinstance(rows, list):
        return rows
    output = []
    for cinema in payload.get("cinemas", []):
        for session in cinema.get("sessions", []):
            output.append({"cinema_id": str(cinema.get("id", "")),
                           "cinema_name": cinema.get("name", ""),
                           "cinema_address": cinema.get("address", ""),
                           "session": session})
    return output


def build_queue(payload: dict[str, Any], *, repo_root: str | Path = ".") -> dict[str, Any]:
    movie = payload.get("movie") or {}
    city = payload.get("city") or ""
    date = payload.get("date") or ""
    if not movie.get("id") or not date:
        raise ValueError("discovery JSON must include movie.id and date")
    root = Path(repo_root)
    unique: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in _session_rows(payload):
        nested = row.get("session") if isinstance(row.get("session"), dict) else row
        cinema_id = str(row.get("cinema_id") or row.get("cinema", {}).get("id") or "")
        session_id = str(nested.get("id") or row.get("session_id") or "")
        if not cinema_id or not session_id:
            continue
        key = (date, cinema_id, session_id)
        entry = unique.setdefault(key, {
            "date": date, "cinema_id": cinema_id,
            "cinema_name": row.get("cinema_name") or row.get("venue") or "",
            "cinema_address": row.get("cinema_address") or row.get("address") or "",
            "session_id": session_id,
            "starts_at": nested.get("start_time") or nested.get("starts_at") or "",
            "language": nested.get("language") or "",
            "format": nested.get("format") or "",
            "screen": nested.get("screen") or "",
            "min_price": nested.get("min_price"),
            "max_price": nested.get("max_price"),
            "available_seats_reported": nested.get("available_seats"),
            "discovered_by": list(row.get("discovered_by") or []),
        })
        for source in row.get("discovered_by") or []:
            if source not in entry["discovered_by"]:
                entry["discovered_by"].append(source)
    items = []
    for item in sorted(unique.values(), key=lambda x: (x["cinema_name"], x["starts_at"], x["session_id"])):
        snapshot_dir = root / "data" / "snapshots" / "district" / item["session_id"]
        has_snapshot = snapshot_dir.exists() and any(snapshot_dir.glob("*.json"))
        incoming = list((root / "data" / "incoming" / "district").glob("*.json"))
        has_incoming = False
        for path in incoming:
            try:
                capture = json.loads(path.read_text(encoding="utf-8"))
                if str((capture.get("seat_map") or {}).get("show_id", "")) == item["session_id"]:
                    has_incoming = True
                    break
            except (OSError, json.JSONDecodeError):
                continue
        item["collection_status"] = "captured" if has_snapshot else ("incoming" if has_incoming else "pending_seat_map")
        items.append(item)
    total = len(items)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "movie": movie, "city": city, "date": date,
        "discovery_summary": payload.get("summary", {}),
        "queue_summary": {
            "unique_sessions": total,
            "captured": sum(x["collection_status"] == "captured" for x in items),
            "incoming": sum(x["collection_status"] == "incoming" for x in items),
            "pending_seat_map": sum(x["collection_status"] == "pending_seat_map" for x in items),
        },
        "limitations": [
            "This queue is derived from the supplied discovery response only; it does not prove complete city coverage.",
            "GitHub Actions does not inherit the authenticated District MCP session and cannot fetch seat maps from it.",
            "Provider available_seats is a listing-time observation, not a seat-level count or paid-sales figure.",
        ],
        "sessions": items,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    queue = build_queue(payload, repo_root=args.repo_root)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(queue["queue_summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()