"""Offline, idempotent registry builder for provider discovery exports."""
from __future__ import annotations
import argparse, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def _rows(payload):
    if isinstance(payload.get("sessions"), list):
        return payload["sessions"]
    rows = []
    for cinema in payload.get("cinemas", []):
        for session in cinema.get("sessions", []):
            rows.append({"cinema_id": cinema.get("id"), "cinema_name": cinema.get("name"),
                         "cinema_address": cinema.get("address"), "session": session,
                         "discovered_by": cinema.get("discovery_filters", [])})
    return rows


def build_registry(files, repo_root="."):
    root = Path(repo_root)
    unique = {}
    source_count = 0
    cinema_details = {}
    for raw in sorted((Path(x) for x in files), key=str):
        path = raw if raw.is_absolute() else root / raw
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid discovery file {path}: {exc}") from exc
        source_count += 1
        movie = payload.get("movie") or {}
        movie_id = str(movie.get("id") or "").strip()
        show_date = str(payload.get("date") or "").strip()
        if not movie_id or not show_date:
            raise ValueError(f"Discovery file requires movie.id and date: {path}")
        platform = str(payload.get("platform") or payload.get("source") or "district").lower()
        for cinema in payload.get("cinemas", []):
            cid = str(cinema.get("id") or "")
            if cid:
                cinema_details[(platform, cid)] = cinema
        for row in _rows(payload):
            session = row.get("session") if isinstance(row.get("session"), dict) else row
            cinema_id = str(row.get("cinema_id") or (row.get("cinema") or {}).get("id") or "").strip()
            session_id = str(session.get("id") or row.get("session_id") or "").strip()
            if not cinema_id or not session_id:
                continue
            key = (platform, movie_id, show_date, cinema_id, session_id)
            details = cinema_details.get((platform, cinema_id), {})
            if key not in unique:
                unique[key] = {
                    "platform": platform, "movie_id": movie_id,
                    "movie_title": str(movie.get("title") or ""),
                    "show_date": show_date, "city": str(payload.get("city") or ""),
                    "cinema_id": cinema_id,
                    "cinema_name": str(row.get("cinema_name") or row.get("venue") or ""),
                    "cinema_address": str(row.get("cinema_address") or row.get("address") or details.get("address") or ""),
                    "session_id": session_id,
                    "starts_at": str(session.get("start_time") or session.get("starts_at") or ""),
                    "language": str(session.get("language") or ""),
                    "format": str(session.get("format") or ""),
                    "screen": str(session.get("screen") or ""),
                    "min_price": session.get("min_price"), "max_price": session.get("max_price"),
                    "available_seats_reported": session.get("available_seats"),
                    "discovered_by": [], "source_files": [],
                }
            item = unique[key]
            for source in row.get("discovered_by") or []:
                if str(source) not in item["discovered_by"]:
                    item["discovered_by"].append(str(source))
            source_name = str(raw).replace("\\", "/")
            if source_name not in item["source_files"]:
                item["source_files"].append(source_name)
            for field, value in (
                ("cinema_name", row.get("cinema_name") or row.get("venue")),
                ("cinema_address", row.get("cinema_address") or row.get("address") or details.get("address")),
                ("starts_at", session.get("start_time") or session.get("starts_at")),
                ("language", session.get("language")), ("format", session.get("format")),
                ("screen", session.get("screen")), ("min_price", session.get("min_price")),
                ("max_price", session.get("max_price")),
                ("available_seats_reported", session.get("available_seats")),
            ):
                if item.get(field) in (None, "") and value not in (None, ""):
                    item[field] = value

    incoming = defaultdict(set)
    incoming_dir = root / "data/incoming/district"
    if incoming_dir.exists():
        for path in incoming_dir.glob("*.json"):
            try:
                capture = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            seatmap = capture.get("seat_map") or {}
            sid = str(seatmap.get("show_id") or "")
            if sid:
                incoming[sid].add(str((capture.get("show") or {}).get("venue") or ""))

    now = datetime.now(timezone.utc)
    records = list(unique.values())
    for item in records:
        sid = item["session_id"]
        snapshot_dir = root / "data/snapshots/district" / sid
        has_snapshot = snapshot_dir.exists() and any(snapshot_dir.glob("*.json"))
        try:
            starts = datetime.fromisoformat(item["starts_at"].replace("Z", "+00:00"))
            expired = starts.tzinfo is not None and starts <= now
        except (TypeError, ValueError):
            expired = False
        item["collection_status"] = (
            "captured" if has_snapshot else
            "incoming" if incoming.get(sid) else
            "expired" if expired else
            "pending_seat_map"
        )
    records.sort(key=lambda x: (x["platform"], x["movie_id"], x["show_date"],
                                x["city"], x["cinema_name"], x["starts_at"], x["session_id"]))
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_files": source_count, "unique_sessions": len(records),
        "unique_movies": len({x["movie_id"] for x in records}),
        "unique_cinemas": len({(x["platform"], x["cinema_id"]) for x in records}),
        "captured": sum(x["collection_status"] == "captured" for x in records),
        "incoming": sum(x["collection_status"] == "incoming" for x in records),
        "pending_seat_map": sum(x["collection_status"] == "pending_seat_map" for x in records),
        "expired": sum(x["collection_status"] == "expired" for x in records),
        "limitations": ["Coverage is limited to supplied discovery exports.",
                        "A discovered session does not guarantee a seat map is available.",
                        "Provider booked/sold states are not verified paid transactions."]
    }
    return records, summary


def write_registry(discovery_dir="data/discovery/district",
                   output_dir="data/registry/district", repo_root="."):
    root = Path(repo_root)
    source = root / discovery_dir
    files = sorted(source.glob("*.json")) if source.exists() else []
    records, summary = build_registry(files, repo_root=root)
    target = root / output_dir
    target.mkdir(parents=True, exist_ok=True)
    with (target / "sessions.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    (target / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--discovery-dir", default="data/discovery/district")
    parser.add_argument("--output-dir", default="data/registry/district")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()
    print(json.dumps(write_registry(args.discovery_dir, args.output_dir, args.repo_root)))


if __name__ == "__main__":
    main()
