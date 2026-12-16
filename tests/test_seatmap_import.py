import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from dugout_india.collectors.seatmap_import import import_seatmap


class SeatMapImportTests(unittest.TestCase):
    def payload(self, timestamp="2026-12-16T12:00:00+05:30"):
        return {
            "show": {
                "movie": "Avengers: Doomsday",
                "city": "Chennai",
                "venue": "INOX: The Marina Mall",
                "starts_at": "2026-12-17T23:50:00+05:30",
            },
            "seat_map": {
                "platform": "district",
                "show_id": "district-session-123",
                "fetched_at": timestamp,
                "areas": [{"code": "CLUB", "name": "Club", "price": 210.98}],
                "rows": [{
                    "label": "A",
                    "seats": [
                        {"number": "1", "area_code": "CLUB", "area_name": "Club",
                         "status": "available", "price": 210.98},
                        {"number": "2", "area_code": "CLUB", "area_name": "Club",
                         "status": "booked", "price": 210.98},
                        {"number": "3", "area_code": "CLUB", "area_name": "Club",
                         "status": "held", "price": 210.98},
                    ],
                }],
            },
        }

    def test_import_persists_snapshot_and_provenance(self):
        with TemporaryDirectory() as temp:
            input_path = Path(temp) / "capture.json"
            input_path.write_text(json.dumps(self.payload()), encoding="utf-8")
            result = import_seatmap(
                input_path, data_dir=Path(temp) / "data",
                source_note="Permitted manual export",
            )
            self.assertEqual(result["status"], "snapshot_saved")
            self.assertEqual(result["summary"]["booked_status"], 1)
            self.assertEqual(result["summary"]["held"], 1)
            self.assertFalse(result["paid_sales_verified"])
            saved = json.loads(Path(result["snapshot_path"]).read_text(encoding="utf-8"))
            self.assertEqual(saved["provenance"]["source_note"], "Permitted manual export")
            self.assertFalse(saved["provenance"]["authorisation_verified_by_importer"])

    def test_rejects_credentials(self):
        with TemporaryDirectory() as temp:
            input_path = Path(temp) / "capture.json"
            payload = self.payload()
            payload["authorization"] = "Bearer secret"
            input_path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "credential-like field"):
                import_seatmap(input_path, data_dir=Path(temp) / "data")

    def test_rejects_missing_envelope_fields(self):
        with TemporaryDirectory() as temp:
            input_path = Path(temp) / "capture.json"
            input_path.write_text(json.dumps({"rows": []}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "show.*seat_map"):
                import_seatmap(input_path, data_dir=Path(temp) / "data")


if __name__ == "__main__":
    unittest.main()
