"""Adapt a full seatfinder JSON result into Dugout's offline import envelope.

This module makes no network requests. It accepts an exported seatfinder
seats --json --detail full result and selects exactly one show.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value


def convert_seatfinder_result(
    payload: dict[str, Any], *, show_id: str
) -> dict[str, Any]:
    """Convert exactly one full seatfinder show into Dugout's capture envelope."""
    if not show_id.strip():
        raise ValueError("show_id must not be empty")

    data = _object(payload.get("data"), "data")
    shows = data.get("shows")
    if not isinstance(shows, list):
        raise ValueError("seatfinder result must contain data.shows as a list")

    matches = [
        item for item in shows
        if isinstance(item, dict)
        and str(item.get("show_id") or "") == show_id
    ]
    if len(matches) != 1:
        raise ValueError(
            f"expected exactly one show matching show_id {show_id!r}; found {len(matches)}"
        )

    item = _object(matches[0], "selected show")
    seat_map = _object(item.get("seat_map"), "selected show seat_map")
    rows = seat_map.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError(
            "selected show has no full seat-map rows; rerun seatfinder with --detail full"
        )

    venue = item.get("venue") or {}
    if isinstance(venue, str):
        venue_name, screen = venue, ""
    else:
        venue_obj = _object(venue, "venue")
        venue_name = str(venue_obj.get("name") or "")
        screen = str(venue_obj.get("screen") or "")

    platform = str(seat_map.get("platform") or item.get("platform") or "").lower()
    if platform != "district":
        raise ValueError("this adapter currently accepts District results only")

    normalized_rows: list[dict[str, Any]] = []
    for row in rows:
        row_obj = _object(row, "seat-map row")
        label = str(row_obj.get("label") or "")
        seats = row_obj.get("seats")
        if not label or not isinstance(seats, list):
            raise ValueError("each row must have a label and a seats list")
        normalized_seats: list[dict[str, Any]] = []
        for seat in seats:
            seat_obj = _object(seat, "seat")
            status = str(seat_obj.get("status") or "unknown").lower()
            if status == "accessible":
                status = "available"
            normalized_seats.append(
                {
                    "number": str(seat_obj.get("number") or ""),
                    "area_code": str(seat_obj.get("area_code") or ""),
                    "area_name": str(seat_obj.get("area_name") or ""),
                    "status": status,
                    "price": seat_obj.get("price"),
                    "seat_type": str(seat_obj.get("seat_type") or ""),
                }
            )
        normalized_rows.append({"label": label, "seats": normalized_seats})

    if not any(row["seats"] for row in normalized_rows):
        raise ValueError("selected seat map contains no seats")

    show = {
        "movie": str(item.get("movie") or data.get("movie") or ""),
        "city": str(item.get("city") or data.get("city") or ""),
        "venue": venue_name,
        "starts_at": str(item.get("starts_at") or ""),
        "screen": screen,
        "format": str(item.get("format") or ""),
        "platform": platform,
    }
    converted_map = {
        "platform": platform,
        "show_id": str(seat_map.get("show_id") or item.get("show_id") or show_id),
        "fetched_at": str(seat_map.get("fetched_at") or payload.get("generated_at") or ""),
        "areas": seat_map.get("areas") or [],
        "rows": normalized_rows,
        "warnings": seat_map.get("warnings") or [],
    }
    if not converted_map["fetched_at"]:
        raise ValueError("seatfinder result has no fetched_at/generated_at timestamp")

    return {"show": show, "seat_map": converted_map}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert one full District seatfinder JSON result for Dugout."
    )
    parser.add_argument("--input", required=True, help="seatfinder JSON output file")
    parser.add_argument("--show-id", required=True, help="Exact stable District show_id")
    parser.add_argument("--output", required=True, help="Dugout capture-envelope output path")
    args = parser.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    payload = _object(payload, "input")
    converted = convert_seatfinder_result(payload, show_id=args.show_id)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(converted, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "converted",
        "platform": converted["seat_map"]["platform"],
        "show_id": converted["seat_map"]["show_id"],
        "rows": len(converted["seat_map"]["rows"]),
        "seats": sum(len(row["seats"]) for row in converted["seat_map"]["rows"]),
        "output": str(output),
        "paid_sales_verified": False,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
