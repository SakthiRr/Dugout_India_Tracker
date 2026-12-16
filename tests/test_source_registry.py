import tempfile
import unittest
from pathlib import Path

from dugout_india.source_registry import load_registry, source_summary, validate_registry

ROOT = Path(__file__).resolve().parents[1]


class SourceRegistryTests(unittest.TestCase):
    def test_repository_registry_validates(self):
        registry = load_registry(ROOT / "config" / "source_registry.json")
        self.assertGreaterEqual(len(registry["sources"]), 5)

    def test_blocked_sources_are_not_reported_as_zero(self):
        registry = load_registry(ROOT / "config" / "source_registry.json")
        summary = source_summary(registry)
        self.assertIn("not zero listings or zero sales", summary["integrity_rule"])
        pvr = next(s for s in summary["sources"] if s["source_code"] == "pvr_inox")
        self.assertEqual(pvr["access_status"], "blocked")

    def test_invalid_capability_is_rejected(self):
        registry = {
            "version": 1,
            "sources": [{
                "source_code": "x", "access_mode": "public_web",
                "access_status": "candidate", "evidence_note": "test",
                "capabilities": {"seat_status": "yes"}
            }]
        }
        with self.assertRaises(ValueError):
            validate_registry(registry)

    def test_duplicate_source_code_is_rejected(self):
        source = {
            "source_code": "x", "access_mode": "public_web",
            "access_status": "candidate", "evidence_note": "test",
            "capabilities": {}
        }
        with self.assertRaises(ValueError):
            validate_registry({"version": 1, "sources": [source, source]})


if __name__ == "__main__":
    unittest.main()
