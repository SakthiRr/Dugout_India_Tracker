from copy import deepcopy

import pytest

from dugout_india.collectors.seatmap_history import (
    build_seat_snapshot,
    diff_seat_snapshots,
)


def sample_map():
    return {
        "platform": "district",
        "show_id": "district|cinema-1|session-9|2026-12-17",
        "fetched_at": "2026-12-16T12:00:00+05:30",
        "areas": [{"code": "CLUB", "name": "Club", "price": 210.98}],
        "rows": [
            {
                "label": "A",
                "seats": [
                    {"row": "A", "number": "1", "area_code": "CLUB",
                     "area_name": "Club", "status": "available", "price": 210.98},
                    {"row": "A", "number": "2", "area_code": "CLUB",
                     "area_name": "Club", "status": "booked", "price": 210.98},
                    {"row": "A", "number": "3", "area_code": "CLUB",
                     "area_name": "Club", "status": "held", "price": 210.98},
                    {"row": "A", "number": "4", "area_code": "CLUB",
                     "area_name": "Club", "status": "unknown", "price": None},
                ],
            }
        ],
    }


def test_snapshot_keeps_booked_held_unknown_separate():
    snapshot = build_seat_snapshot(
        {"movie": "Avengers: Doomsday", "city": "Chennai",
         "venue": "INOX Marina Mall", "starts_at": "2026-12-17T23:50+05:30"},
        sample_map(),
    )
    assert snapshot["summary"]["total_seats"] == 4
    assert snapshot["summary"]["available"] == 1
    assert snapshot["summary"]["booked_status"] == 1
    assert snapshot["summary"]["held"] == 1
    assert snapshot["summary"]["unknown"] == 1
    assert snapshot["summary"]["booked_status_price_estimate"] == 210.98
    assert snapshot["summary"]["paid_sales_verified"] is False


def test_diff_reports_seat_transitions_without_claiming_sales():
    first = build_seat_snapshot({}, sample_map())
    changed = sample_map()
    changed["fetched_at"] = "2026-12-16T13:00:00+05:30"
    changed["rows"][0]["seats"][0]["status"] = "booked"
    second = build_seat_snapshot({}, changed)
    diff = diff_seat_snapshots(first, second)
    assert diff["compared_seats"] == 4
    assert diff["transition_counts"] == {"available->booked": 1}
    assert diff["paid_sales_verified"] is False


def test_different_shows_cannot_be_compared():
    first = build_seat_snapshot({}, sample_map())
    other = deepcopy(sample_map())
    other["show_id"] = "district|cinema-2|session-10|2026-12-17"
    second = build_seat_snapshot({}, other)
    with pytest.raises(ValueError, match="different shows"):
        diff_seat_snapshots(first, second)


def test_empty_or_unidentified_seatmap_is_rejected():
    empty = sample_map()
    empty["rows"] = []
    with pytest.raises(ValueError, match="no named seats"):
        build_seat_snapshot({}, empty)


def test_unknown_provider_status_is_not_assumed_booked():
    raw = sample_map()
    raw["rows"][0]["seats"][0]["status"] = "blocked_by_provider"
    snapshot = build_seat_snapshot({}, raw)
    assert snapshot["summary"]["unknown"] == 2
    assert snapshot["summary"]["booked_status"] == 1
