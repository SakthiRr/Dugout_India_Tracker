"""Normalize completed seat-map captures into immutable snapshots and diffs.

This module is network-free. It never equates unavailable, held or blocked seats
with confirmed bookings or completed paid transactions.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

from dugout_india.collectors.seat_state import normalize_seat_state


def _seat_rows(seat_map: dict[str, Any]) -> list[dict[str, Any]]:
    rows = seat_map.get("rows") or seat_map.get("seat_map", {}).get("rows") or []
    if not isinstance(rows, list):
        raise ValueError("seat map rows must be a list")
    return rows


def _seat_key(row: dict[str, Any], seat: dict[str, Any]) -> str:
    row_label = str(seat.get("row") or row.get("label") or "")
    number = str(seat.get("number") or seat.get("label") or "")
    area = str(seat.get("area_code") or "")
    if not row_label or not number:
        raise ValueError("every seat requires a row and seat number")
    return f"{area}|{row_label}|{number}"


def build_seat_snapshot(
    show: dict[str, Any],
    seat_map: dict[str, Any],
    *,
    captured_at: str | None = None,
) -> dict[str, Any]:
    """Create a stable, JSON-serializable snapshot from one full seat-map result."""
    platform = str(seat_map.get("platform") or show.get("platform") or "").lower()
    show_id = str(seat_map.get("show_id") or show.get("show_id") or "")
    if platform not in {"bms", "bookmyshow", "district"}:
        raise ValueError("platform must identify BMS or District")
    if not show_id:
        raise ValueError("show_id is required")

    observed = captured_at or seat_map.get("fetched_at") or datetime.now(
        timezone.utc
    ).isoformat()
    states: Counter[str] = Counter()
    seats: dict[str, dict[str, Any]] = {}
    for row in _seat_rows(seat_map):
        if not isinstance(row, dict):
            continue
        for seat in row.get("seats") or []:
            if not isinstance(seat, dict):
                continue
            raw_status = seat.get("status")
            normalized = normalize_seat_state(raw_status)
            key = _seat_key(row, seat)
            if key in seats:
                raise ValueError(f"duplicate seat identity: {key}")
            price = seat.get("price")
            seats[key] = {
                "row": str(seat.get("row") or row.get("label") or ""),
                "number": str(seat.get("number") or seat.get("label") or ""),
                "area_code": str(seat.get("area_code") or ""),
                "area_name": str(seat.get("area_name") or ""),
                "status": normalized["seat_status"],
                "status_evidence": normalized["status_evidence"],
                "source_status": normalized["source_status_code"],
                "price": float(price) if price is not None else None,
                "seat_type": str(seat.get("seat_type") or ""),
            }
            states[normalized["seat_status"]] += 1

    if not seats:
        raise ValueError("seat map contains no named seats")

    booked_estimate = sum(
        seat["price"] or 0.0
        for seat in seats.values()
        if seat["status"] == "booked" and seat["price"] is not None
    )
    priced_booked = sum(
        1 for seat in seats.values()
        if seat["status"] == "booked" and seat["price"] is not None
    )
    total = len(seats)
    occupied_status = states["booked"] + states["held"]
    return {
        "schema_version": 2,
        "source": "seatfinder-adapted",
        "platform": "bms" if platform in {"bms", "bookmyshow"} else "district",
        "show_id": show_id,
        "captured_at": observed,
        "show": {
            "movie": show.get("movie") or show.get("movie_title") or "",
            "city": show.get("city") or "",
            "venue": show.get("venue") or show.get("venue_name") or "",
            "starts_at": show.get("starts_at") or "",
            "screen": show.get("screen") or "",
            "format": show.get("format") or "",
        },
        "summary": {
            "total_seats": total,
            "available": states["available"],
            "booked_status": states["booked"],
            "held": states["held"],
            "blocked": states["blocked"],
            "not_for_sale": states["not_for_sale"],
            "unavailable_unknown": states["unavailable_unknown"],
            "unknown": states["unknown"],
            "occupied_or_held_pct": round(occupied_status / total * 100, 2),
            "booked_status_price_estimate": round(booked_estimate, 2),
            "booked_status_priced_seats": priced_booked,
            "currency": "INR",
            "paid_sales_verified": False,
            "counts_reconcile_to_total": sum(states.values()) == total,
        },
        "seats": dict(sorted(seats.items())),
        "areas": seat_map.get("areas") or [],
        "warnings": seat_map.get("warnings") or [],
        "raw_source_payload": seat_map,
    }


def diff_seat_snapshots(
    previous: dict[str, Any], current: dict[str, Any]
) -> dict[str, Any]:
    """Compare two captures of the same show using stable area/row/seat keys."""
    if previous.get("show_id") != current.get("show_id"):
        raise ValueError("cannot compare snapshots from different shows")
    if previous.get("platform") != current.get("platform"):
        raise ValueError("cannot compare snapshots from different platforms")

    before = previous.get("seats") or {}
    after = current.get("seats") or {}
    changes = []
    for key in sorted(set(before) | set(after)):
        old = before.get(key)
        new = after.get(key)
        if old is None:
            changes.append({"seat": key, "from": None, "to": new["status"], "change": "added"})
        elif new is None:
            changes.append({"seat": key, "from": old["status"], "to": None, "change": "removed"})
        elif old.get("status") != new.get("status"):
            changes.append({
                "seat": key,
                "from": old.get("status"),
                "to": new.get("status"),
                "change": "status_changed",
            })

    transitions = Counter(
        f"{item['from'] or 'missing'}->{item['to'] or 'missing'}"
        for item in changes
    )
    return {
        "schema_version": 2,
        "platform": current["platform"],
        "show_id": current["show_id"],
        "previous_captured_at": previous.get("captured_at"),
        "current_captured_at": current.get("captured_at"),
        "compared_seats": len(set(before) & set(after)),
        "changes": changes,
        "transition_counts": dict(sorted(transitions.items())),
        "paid_sales_verified": False,
        "interpretation": (
            "Only explicit booked labels contribute to the booked-status estimate. "
            "Blocked, held, not-for-sale and unavailable-unknown seats remain separate. "
            "A booked label is still not proof of a completed paid transaction."
        ),
    }


def persist_seat_snapshot(
    snapshot: dict[str, Any],
    data_dir: str | Path = "data",
) -> dict[str, str | None]:
    """Persist an immutable snapshot and, when possible, its diff from the last one."""
    platform = str(snapshot.get("platform") or "")
    show_id = str(snapshot.get("show_id") or "")
    captured_at = str(snapshot.get("captured_at") or "")
    if not platform or not show_id or not captured_at:
        raise ValueError("snapshot platform, show_id and captured_at are required")

    safe_show = re.sub(r"[^A-Za-z0-9_.-]+", "_", show_id).strip("._")
    safe_time = re.sub(r"[^0-9TZ-]+", "-", captured_at).strip("-")
    if not safe_show or not safe_time:
        raise ValueError("snapshot identity cannot be converted to a safe filename")

    root = Path(data_dir)
    show_dir = root / "snapshots" / platform / safe_show
    show_dir.mkdir(parents=True, exist_ok=True)
    target = show_dir / f"{safe_time}.json"
    if target.exists():
        raise FileExistsError(f"refusing to overwrite snapshot: {target}")

    prior_files = sorted(show_dir.glob("*.json"))
    previous = None
    if prior_files:
        previous = json.loads(prior_files[-1].read_text(encoding="utf-8"))

    target.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    diff_path: Path | None = None
    if previous is not None:
        diff = diff_seat_snapshots(previous, snapshot)
        diff_dir = root / "diffs" / platform / safe_show
        diff_dir.mkdir(parents=True, exist_ok=True)
        diff_path = diff_dir / f"{safe_time}.json"
        diff_path.write_text(
            json.dumps(diff, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    return {
        "snapshot_path": str(target),
        "diff_path": str(diff_path) if diff_path else None,
    }
