import json
import tempfile
import unittest
from pathlib import Path

from dugout_india.collectors.district_import import import_payload
from dugout_india.db import initialize_database

ROOT = Path(__file__).resolve().parents[1]


class DistrictRawImportTests(unittest.TestCase):
    def test_import_stores_raw_payload_without_inventing_sales(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "district-export.json"
            database = root / "tracker.db"
            source.write_text(json.dumps({
                "tool": "execute",
                "result": {"movie": "Example", "shows": [{"show_id": "x1"}]}
            }), encoding="utf-8")
            result = import_payload(
                source, database, "2026-12-16T00:00:00Z", "authorised test export"
            )
            self.assertEqual(result["status"], "imported_unreviewed")
            self.assertEqual(result["normalized_records_created"], 0)
            self.assertFalse(result["sales_inferred"])
            import sqlite3
            with sqlite3.connect(database) as connection:
                row = connection.execute(
                    "SELECT review_status, payload_json FROM raw_source_payloads"
                ).fetchone()
            self.assertEqual(row[0], "unreviewed")
            self.assertIn('"movie":"Example"', row[1])

    def test_duplicate_payload_is_ignored(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "payload.json"
            source.write_text('{"shows":[]}', encoding="utf-8")
            database = root / "tracker.db"
            first = import_payload(source, database, "2026-12-16T00:00:00Z")
            second = import_payload(source, database, "2026-12-16T00:01:00Z")
            self.assertEqual(first["status"], "imported_unreviewed")
            self.assertEqual(second["status"], "duplicate_ignored")

    def test_credentials_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "payload.json"
            source.write_text('{"access_token":"do-not-store"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                import_payload(source, Path(temp_dir) / "tracker.db")


if __name__ == "__main__":
    unittest.main()
