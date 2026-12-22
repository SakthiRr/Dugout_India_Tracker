from copy import deepcopy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from dugout_india.collectors.seatmap_history import (
    build_seat_snapshot,
    diff_seat_snapshots,
    persist_seat_snapshot,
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


class SeatMapHistoryTests(unittest.TestCase):
    def test_phase_one_counts_available_and_unavailable_only(self):
        snapshot = build_seat_snapshot(
            {"movie": "Avengers: Doomsday", "city": "Chennai",
             "venue": "INOX Marina Mall", "starts_at": "2026-12-17T23:50+05:30"},
            sample_map(),
        )
        self.assertEqual(snapshot["summary"]["total_seats"], 4)
        self.assertEqual(snapshot["summary"]["available"], 1)
        self.assertEqual(snapshot["summary"]["unavailable"], 3)
        self.assertEqual(snapshot["summary"]["source_status_counts"]["booked"], 1)
        self.assertEqual(snapshot["summary"]["source_status_counts"]["held"], 1)
        self.assertEqual(snapshot["summary"]["source_status_counts"]["unknown"], 1)
        self.assertFalse(snapshot["summary"]["paid_sales_verified"])

    def test_diff_reports_seat_transitions_without_claiming_sales(self):
        first = build_seat_snapshot({}, sample_map())
        changed = sample_map()
        changed["fetched_at"] = "2026-12-16T13:00:00+05:30"
        changed["rows"][0]["seats"][0]["status"] = "booked"
        second = build_seat_snapshot({}, changed)
        diff = diff_seat_snapshots(first, second)
        self.assertEqual(diff["compared_seats"], 4)
        self.assertEqual(diff["transition_counts"], {"available->unavailable": 1})
        self.assertFalse(diff["paid_sales_verified"])

    def test_booked_to_held_stays_unavailable_in_phase_one(self):
        first_map = sample_map()
        second_map = sample_map()
        second_map["fetched_at"] = "2026-12-16T13:00:00+05:30"
        second_map["rows"][0]["seats"][1]["status"] = "held"
        first = build_seat_snapshot({}, first_map)
        second = build_seat_snapshot({}, second_map)
        diff = diff_seat_snapshots(first, second)
        self.assertEqual(diff["changes"], [])
        self.assertEqual(second["seats"]["CLUB|A|2"]["availability"], "unavailable")
        self.assertEqual(second["seats"]["CLUB|A|2"]["source_status"], "held")

    def test_different_shows_cannot_be_compared(self):
        first = build_seat_snapshot({}, sample_map())
        other = deepcopy(sample_map())
        other["show_id"] = "district|cinema-2|session-10|2026-12-17"
        second = build_seat_snapshot({}, other)
        with self.assertRaisesRegex(ValueError, "different shows"):
            diff_seat_snapshots(first, second)

    def test_explicit_blocked_seats_are_not_booked(self):
        raw = sample_map()
        raw["rows"][0]["seats"][0]["status"] = "blocked"
        snapshot = build_seat_snapshot({}, raw)
        self.assertEqual(snapshot["summary"]["unavailable"], 4)
        self.assertEqual(snapshot["seats"]["CLUB|A|1"]["availability"], "unavailable")

    def test_empty_seatmap_is_rejected(self):
        empty = sample_map()
        empty["rows"] = []
        with self.assertRaisesRegex(ValueError, "no named seats"):
            build_seat_snapshot({}, empty)

    def test_persist_creates_immutable_snapshots_and_diff(self):
        with TemporaryDirectory() as temp:
            first_map = sample_map()
            first_map["fetched_at"] = "2026-12-16T12:00:00+05:30"
            first = build_seat_snapshot({}, first_map)
            saved_first = persist_seat_snapshot(first, temp)
            self.assertTrue(Path(saved_first["snapshot_path"]).exists())
            self.assertIsNone(saved_first["diff_path"])

            second_map = sample_map()
            second_map["fetched_at"] = "2026-12-16T13:00:00+05:30"
            second_map["rows"][0]["seats"][0]["status"] = "booked"
            second = build_seat_snapshot({}, second_map)
            saved_second = persist_seat_snapshot(second, temp)
            self.assertTrue(Path(saved_second["snapshot_path"]).exists())
            self.assertTrue(Path(saved_second["diff_path"]).exists())

            with self.assertRaises(FileExistsError):
                persist_seat_snapshot(second, temp)

    def test_unrecognized_provider_status_becomes_unknown(self):
        raw = sample_map()
        raw["rows"][0]["seats"][0]["status"] = "blocked_by_provider"
        snapshot = build_seat_snapshot({}, raw)
        self.assertEqual(snapshot["summary"]["unavailable"], 4)
        self.assertIn("unknown", snapshot["summary"]["source_status_counts"])


if __name__ == "__main__":
    unittest.main()
