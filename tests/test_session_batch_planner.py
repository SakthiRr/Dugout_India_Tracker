import json
import tempfile
import unittest
from pathlib import Path
from dugout_india.collectors.session_batch_planner import plan_batches


class SessionBatchPlannerTests(unittest.TestCase):
    def test_batches_only_pending_sessions_and_respects_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "sessions.jsonl"
            records = [
                {"session_id": f"s{i}", "collection_status": "pending_seat_map",
                 "starts_at": f"2026-12-24T{10+i:02d}:00:00+05:30"}
                for i in range(5)
            ]
            records += [{"session_id":"done","collection_status":"captured"}]
            registry.write_text("\n".join(json.dumps(x) for x in records))
            summary = plan_batches(registry, root / "batches", batch_size=2)
            self.assertEqual(summary["eligible_sessions"], 5)
            self.assertEqual(summary["batch_count"], 3)
            self.assertEqual([x["item_count"] for x in summary["batches"]], [2,2,1])

    def test_empty_queue_creates_zero_batches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "sessions.jsonl"
            registry.write_text(json.dumps({"session_id":"old","collection_status":"expired"}))
            summary = plan_batches(registry, root / "batches")
            self.assertEqual(summary["eligible_sessions"], 0)
            self.assertEqual(summary["batch_count"], 0)

    def test_batch_size_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "sessions.jsonl"
            registry.write_text("")
            with self.assertRaises(ValueError):
                plan_batches(registry, root / "batches", batch_size=0)


if __name__ == "__main__":
    unittest.main()
