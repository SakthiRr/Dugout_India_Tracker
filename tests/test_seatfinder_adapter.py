import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from dugout_india.collectors.seatfinder_adapter import convert_seatfinder_result
from dugout_india.collectors.seatmap_history import build_seat_snapshot
from dugout_india.collectors.seatmap_import import import_seatmap


def fixture():
    return {
        "generated_at": "2026-12-22T17:00:00+05:30",
        "data": {
            "movie": "Avengers: Doomsday",
            "city": "Chennai",
            "shows": [
                {
                    "platform": "district",
                    "show_id": "district|123|456|2026-12-22",
                    "movie": "Avengers: Doomsday",
                    "city": "Chennai",
                    "venue": {"id": "123", "name": "INOX: The Marina Mall", "screen": "Screen 1"},
                    "starts_at": "2026-12-22T23:55:00+05:30",
                    "format": "3D",
                    "seat_map": {
                        "platform": "district",
                        "show_id": "district|123|456|2026-12-22",
                        "fetched_at": "2026-12-22T17:00:00+05:30",
                        "areas": [{"code": "CLUB", "name": "Club", "price": 210.98}],
                        "rows": [{
                            "label": "A",
                            "seats": [
                                {"number": "1", "area_code": "CLUB", "area_name": "Club", "status": "available", "price": 210.98},
                                {"number": "2", "area_code": "CLUB", "area_name": "Club", "status": "accessible", "price": 210.98},
                                {"number": "3", "area_code": "CLUB", "area_name": "Club", "status": "booked", "price": 210.98},
                                {"number": "4", "area_code": "CLUB", "area_name": "Club", "status": "held", "price": 210.98},
                                {"number": "5", "area_code": "CLUB", "area_name": "Club", "status": "unknown", "price": 210.98},
                            ],
                        }],
                    },
                }
            ],
        },
    }


class SeatfinderAdapterTests(unittest.TestCase):
    show_id = "district|123|456|2026-12-22"

    def test_converts_one_district_show_and_preserves_statuses(self):
        result = convert_seatfinder_result(fixture(), show_id=self.show_id)
        self.assertEqual(result["show"]["venue"], "INOX: The Marina Mall")
        self.assertEqual(result["show"]["starts_at"], "2026-12-22T23:55:00+05:30")
        seats = result["seat_map"]["rows"][0]["seats"]
        self.assertEqual(
            [seat["status"] for seat in seats],
            ["available", "accessible", "booked", "held", "unknown"],
        )
        self.assertEqual(seats[2]["price"], 210.98)

    def test_importer_keeps_held_and_unknown_out_of_booked_count(self):
        converted = convert_seatfinder_result(fixture(), show_id=self.show_id)
        snapshot = build_seat_snapshot(
            converted["show"], converted["seat_map"]
        )
        summary = snapshot["summary"]
        self.assertEqual(summary["total_seats"], 5)
        self.assertEqual(summary["available"], 2)
        self.assertEqual(summary["booked_status"], 1)
        self.assertEqual(summary["held"], 1)
        self.assertEqual(summary["unknown"], 1)
        self.assertFalse(summary["paid_sales_verified"])
        accessible = snapshot["seats"]["CLUB|A|2"]
        self.assertEqual(accessible["status"], "available")
        self.assertEqual(accessible["source_status"], "accessible")

    def test_full_adapter_to_persisted_snapshot_pipeline(self):
        converted = convert_seatfinder_result(fixture(), show_id=self.show_id)
        with TemporaryDirectory() as temp:
            input_path = Path(temp) / "converted.json"
            input_path.write_text(json.dumps(converted), encoding="utf-8")
            result = import_seatmap(
                input_path,
                data_dir=Path(temp) / "data",
                source_note="Automated offline fixture validation",
            )

            self.assertEqual(result["status"], "snapshot_saved")
            self.assertEqual(result["platform"], "district")
            self.assertEqual(result["show_id"], self.show_id)
            self.assertEqual(result["summary"]["total_seats"], 5)
            self.assertEqual(result["summary"]["available"], 2)
            self.assertEqual(result["summary"]["booked_status"], 1)
            self.assertEqual(result["summary"]["held"], 1)
            self.assertEqual(result["summary"]["unknown"], 1)
            self.assertFalse(result["paid_sales_verified"])

            saved = json.loads(
                Path(result["snapshot_path"]).read_text(encoding="utf-8")
            )
            self.assertEqual(saved["seats"]["CLUB|A|2"]["source_status"], "accessible")
            self.assertEqual(saved["seats"]["CLUB|A|3"]["status"], "booked")
            self.assertEqual(saved["seats"]["CLUB|A|4"]["status"], "held")
            self.assertEqual(saved["seats"]["CLUB|A|5"]["status"], "unknown")
            self.assertFalse(saved["summary"]["paid_sales_verified"])

    def test_requires_exactly_one_show(self):
        payload = fixture()
        payload["data"]["shows"].append(payload["data"]["shows"][0])
        with self.assertRaisesRegex(ValueError, "found 2"):
            convert_seatfinder_result(payload, show_id=self.show_id)

    def test_rejects_summary_only_output(self):
        payload = fixture()
        payload["data"]["shows"][0]["seat_map"].pop("rows")
        with self.assertRaisesRegex(ValueError, "--detail full"):
            convert_seatfinder_result(payload, show_id=self.show_id)

    def test_rejects_non_district_result(self):
        payload = fixture()
        payload["data"]["shows"][0]["platform"] = "bms"
        payload["data"]["shows"][0]["seat_map"]["platform"] = "bms"
        with self.assertRaisesRegex(ValueError, "District"):
            convert_seatfinder_result(payload, show_id=self.show_id)


if __name__ == "__main__":
    unittest.main()
