import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dugout_india.collectors.adapter import AdapterRegistry, CollectionRequest
from dugout_india.collectors.manual_json import ManualJsonImportAdapter


class ManualJsonAdapterTests(unittest.TestCase):
    def test_authorized_export_is_archived_unreviewed_without_sales(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "export.json"
            source.write_text(json.dumps({"shows": [{"id": "s1"}]}), encoding="utf-8")
            adapter = ManualJsonImportAdapter(root / "tracker.db")
            registry = AdapterRegistry()
            registry.register(adapter)
            result = registry.run(
                "manual_import",
                CollectionRequest(
                    "Example Movie", "Tamil", "2026-12-18",
                    metadata={"input_path": str(source), "source_note": "permitted export"},
                ),
            )
            self.assertEqual(result.status, "partial")
            self.assertEqual(result.scope["normalized_records_created"], 0)
            self.assertEqual(result.scope["import_status"], "imported_unreviewed")
            with sqlite3.connect(root / "tracker.db") as db:
                row = db.execute(
                    "SELECT review_status, payload_json FROM raw_source_payloads"
                ).fetchone()
            self.assertEqual(row[0], "unreviewed")
            self.assertIn('"id":"s1"', row[1])

    def test_duplicate_export_is_not_inserted_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "export.json"
            source.write_text('{"shows":[]}', encoding="utf-8")
            adapter = ManualJsonImportAdapter(root / "tracker.db")
            request = CollectionRequest(
                "Example Movie", None, "2026-12-18",
                metadata={"input_path": str(source)},
            )
            first = adapter.collect(request)
            second = adapter.collect(request)
            self.assertEqual(first.scope["import_status"], "imported_unreviewed")
            self.assertEqual(second.scope["import_status"], "duplicate_ignored")

    def test_credentials_are_rejected_before_database_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "export.json"
            source.write_text('{"nested":{"refresh_token":"secret"}}', encoding="utf-8")
            adapter = ManualJsonImportAdapter(root / "tracker.db")
            request = CollectionRequest(
                "Example Movie", None, "2026-12-18",
                metadata={"input_path": str(source)},
            )
            with self.assertRaises(ValueError):
                adapter.collect(request)
            self.assertFalse((root / "tracker.db").exists())


if __name__ == "__main__":
    unittest.main()
