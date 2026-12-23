import json
import tempfile
import unittest
from pathlib import Path
from dugout_india.collectors.session_registry import build_registry, write_registry


class SessionRegistryTests(unittest.TestCase):
    def test_deduplicates_and_merges_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "data/discovery/district"
            source.mkdir(parents=True)
            payload = {"movie":{"id":"m1","title":"Movie"},"city":"Chennai","date":"2026-12-24",
                       "sessions":[{"cinema_id":"c1","cinema_name":"Cinema",
                         "session":{"id":"s1","start_time":"2026-12-24T18:00:00+05:30"},
                         "discovered_by":["PVR"]}]}
            (source / "a.json").write_text(json.dumps(payload))
            payload["sessions"][0]["discovered_by"] = ["city tile"]
            (source / "b.json").write_text(json.dumps(payload))
            records, summary = build_registry([source/"a.json", source/"b.json"], repo_root=root)
            self.assertEqual(len(records), 1)
            self.assertEqual(summary["unique_sessions"], 1)
            self.assertEqual(set(records[0]["discovered_by"]), {"PVR", "city tile"})
            self.assertEqual(len(records[0]["source_files"]), 2)

    def test_same_session_id_at_different_cinemas_remains_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "discovery.json"
            path.write_text(json.dumps({"movie":{"id":"m"},"date":"2026-12-24",
                "sessions":[{"cinema_id":"c1","session":{"id":"same"}},
                            {"cinema_id":"c2","session":{"id":"same"}}]}))
            records, _ = build_registry([path], repo_root=root)
            self.assertEqual(len(records), 2)

    def test_nested_cinema_payload_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "discovery.json"
            path.write_text(json.dumps({"movie":{"id":"m"},"date":"2026-12-24",
                "cinemas":[{"id":"c1","name":"Cinema","discovery_filters":["INOX"],
                            "sessions":[{"id":"s1"}]}]}))
            records, _ = build_registry([path], repo_root=root)
            self.assertEqual(records[0]["discovered_by"], ["INOX"])

    def test_existing_snapshot_marks_session_captured(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "discovery.json"
            path.write_text(json.dumps({"movie":{"id":"m"},"date":"2026-12-24",
                "sessions":[{"cinema_id":"c1","session":{"id":"s1"}}]}))
            snap = root / "data/snapshots/district/s1"
            snap.mkdir(parents=True)
            (snap / "snapshot.json").write_text("{}")
            records, _ = build_registry([path], repo_root=root)
            self.assertEqual(records[0]["collection_status"], "captured")

    def test_writes_registry_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "data/discovery/district"
            source.mkdir(parents=True)
            (source / "a.json").write_text(json.dumps({"movie":{"id":"m"},"date":"2026-12-24",
                "sessions":[{"cinema_id":"c1","session":{"id":"s1"}}]}))
            summary = write_registry(repo_root=root)
            self.assertEqual(summary["unique_sessions"], 1)
            self.assertTrue((root / "data/registry/district/sessions.jsonl").exists())
            self.assertTrue((root / "data/registry/district/summary.json").exists())


    def test_past_show_is_marked_expired_not_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "discovery.json"
            path.write_text(json.dumps({"movie":{"id":"m"},"date":"2020-01-01",
                "sessions":[{"cinema_id":"c1","session":{"id":"s1",
                  "start_time":"2020-01-01T10:00:00+05:30"}}]}))
            records, summary = build_registry([path], repo_root=root)
            self.assertEqual(records[0]["collection_status"], "expired")
            self.assertEqual(summary["expired"], 1)

    def test_cinema_address_is_enriched_from_cinema_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "discovery.json"
            path.write_text(json.dumps({"movie":{"id":"m"},"date":"2026-12-24",
                "sessions":[{"cinema_id":"c1","cinema_name":"Cinema","session":{"id":"s1"}}],
                "cinemas":[{"id":"c1","name":"Cinema","address":"Main Road"}]}))
            records, _ = build_registry([path], repo_root=root)
            self.assertEqual(records[0]["cinema_address"], "Main Road")

if __name__ == "__main__":
    unittest.main()
