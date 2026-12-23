"""Create bounded, resumable seat-map work batches from the session registry.

This plans work only. It does not call booking providers or fetch seat maps.
"""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone
from pathlib import Path


def plan_batches(registry_path, output_dir, batch_size=50):
    if batch_size < 1 or batch_size > 500:
        raise ValueError("batch_size must be between 1 and 500")
    source = Path(registry_path)
    records = []
    for line_no, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid registry JSONL at line {line_no}: {exc}") from exc
        if item.get("collection_status") == "pending_seat_map":
            records.append(item)
    records.sort(key=lambda x: (
        x.get("starts_at") or "9999",
        x.get("platform") or "",
        x.get("city") or "",
        x.get("cinema_name") or "",
        x.get("session_id") or "",
    ))
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    for old in target.glob("batch-*.json"):
        old.unlink()
    batches = []
    for offset in range(0, len(records), batch_size):
        chunk = records[offset:offset + batch_size]
        number = len(batches) + 1
        name = f"batch-{number:04d}.json"
        payload = {
            "schema_version": 1,
            "batch_id": name.removesuffix(".json"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "ready",
            "item_count": len(chunk),
            "sessions": chunk,
        }
        (target / name).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        batches.append({"file": name, "item_count": len(chunk), "status": "ready"})
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "eligible_sessions": len(records),
        "batch_size": batch_size,
        "batch_count": len(batches),
        "batches": batches,
        "note": "Planning output only; seat maps are not fetched by this workflow.",
    }
    (target / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default="data/registry/district/sessions.jsonl")
    parser.add_argument("--output-dir", default="data/queues/seatmaps/district")
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()
    print(json.dumps(plan_batches(args.registry, args.output_dir, args.batch_size)))


if __name__ == "__main__":
    main()
