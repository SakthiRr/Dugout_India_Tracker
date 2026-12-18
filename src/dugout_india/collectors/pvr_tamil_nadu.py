"""Manual Tamil Nadu PVR/INOX advance-sales proof of concept.

Uses the MIT-licensed reference core in vendor/pvr_reference_core.py.
This collector is deliberately conservative: unclassified seat states stay unknown;
PVR reference currently does not establish ticket price/offer extraction.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from dugout_india.collectors.seat_state import normalize_pvr_status\nfrom dugout_india import vendor  # noqa: F401
from dugout_india.vendor import pvr_reference_core as pvr

ROOT = Path(__file__).resolve().parents[3]
DB_PATH = ROOT / "data" / "tracker.db"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"
PLATFORM_CODE = "pvr_inox_direct"
OPERATOR_CODE = "pvr_inox"


def norm(value: str) -> str:
    return re.sub(r"[^A-Z0-9]+", " ", (value or "").upper()).strip()


def matches_movie(candidate: str, requested: str) -> bool:
    c, q = norm(candidate), norm(requested)
    return bool(q and (q in c or c in q))


def normalize_seat_status(raw_code):
    """Map verified PVR codes conservatively; code 2 is ambiguous, not a sale."""
    return normalize_pvr_status(raw_code)["seat_status"]


def classify_session_error(error: str) -> str:
    """Keep a closed booking window distinct from a technical failure."""
    if "blocked" in (error or "").lower():
        return "blocked"
    if (error or "").strip().lower() == "closed":
        return "unavailable"
    return "failed"


def ensure_movie(db, title: str, language: str | None = None) -> int:
    """Create/find a movie record without inventing a release date."""
    row = db.execute(
        "SELECT movie_id FROM movies WHERE canonical_title=? AND COALESCE(language,'')=COALESCE(?,'')",
        (title, language),
    ).fetchone()
    if row:
        return row[0]
    cur = db.execute(
        "INSERT INTO movies(canonical_title, language) VALUES(?, ?)",
        (title, language),
    )
    return cur.lastrowid


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return db


def seed(db):
    db.execute(
        "INSERT OR IGNORE INTO platforms(platform_code,platform_name,platform_type,base_url,notes) VALUES(?,?,?,?,?)",
        (PLATFORM_CODE, "PVR INOX Direct", "cinema_direct", "https://www.pvrcinemas.com",
         "Read-only public booking API; price/offer coverage not yet verified."),
    )
    db.execute(
        "INSERT OR IGNORE INTO cinema_operators(operator_name,operator_code,website) VALUES(?,?,?)",
        ("PVR INOX", OPERATOR_CODE, "https://www.pvrcinemas.com"),
    )
    return (
        db.execute("SELECT platform_id FROM platforms WHERE platform_code=?", (PLATFORM_CODE,)).fetchone()[0],
        db.execute("SELECT operator_id FROM cinema_operators WHERE operator_code=?", (OPERATOR_CODE,)).fetchone()[0],
    )


def coverage(db, run_id, platform_id, observed, kind, status, details, theatre_id=None, showtime_id=None):
    db.execute(
        """INSERT INTO coverage_observations
        (run_id,theatre_id,showtime_id,platform_id,observed_at,coverage_type,status,details)
        VALUES(?,?,?,?,?,?,?,?)""",
        (run_id, theatre_id, showtime_id, platform_id, observed, kind, status, details[:1000]),
    )


def upsert_theatre(db, operator_id, cinema, city):
    name = cinema.get("name") or "Unknown PVR INOX cinema"
    row = db.execute(
        "SELECT theatre_id FROM theatres WHERE operator_id=? AND canonical_name=? AND city=? AND state='Tamil Nadu'",
        (operator_id, name, city),
    ).fetchone()
    if row:
        theatre_id = row[0]
        db.execute(
            """UPDATE theatres SET address=?,latitude=?,longitude=?,status='source_listed',updated_at=CURRENT_TIMESTAMP
            WHERE theatre_id=?""",
            (cinema.get("address"), cinema.get("lat"), cinema.get("lng"), theatre_id),
        )
    else:
        cur = db.execute(
            """INSERT INTO theatres(operator_id,canonical_name,address,city,state,latitude,longitude,status)
            VALUES(?,?,?,?,?,?,?,?)""",
            (operator_id, name, cinema.get("address"), city, "Tamil Nadu",
             cinema.get("lat"), cinema.get("lng"), "source_listed"),
        )
        theatre_id = cur.lastrowid
    db.execute(
        """INSERT INTO theatre_platform_listings(theatre_id,platform_id,platform_theatre_id,
        first_seen_at,last_seen_at,verification_status)
        VALUES(?,?,?,?,?,'verified')
        ON CONFLICT(platform_id,platform_theatre_id) DO UPDATE SET
        theatre_id=excluded.theatre_id,last_seen_at=excluded.last_seen_at,verification_status='verified'""",
        (theatre_id, platform_id, str(cinema["cinema_id"]), datetime.now(timezone.utc).isoformat(),
         datetime.now(timezone.utc).isoformat()),
    )
    return theatre_id


def capture_seats(db, run_id, platform_id, showtime_id, theatre_id, city, token, observed):
    try:
        payload = pvr._post("ticketing/seatlayout", {"encrypted": token}, city=city)
        output = payload.get("output") or {}
        if payload.get("status") != 200 or not output:
            coverage(db, run_id, platform_id, observed, "seatmap", "unavailable",
                     "Seat-layout endpoint returned no usable map.", theatre_id, showtime_id)
            return 0
        rows = [r for r in output.get("rows") or [] if r.get("t") == "seats"]
        captured = 0
        for row in rows:
            row_label = str(row.get("n") or "")
            for seat in row.get("s") or []:
                label = str(seat.get("sn") or "").strip()
                if not label:
                    continue
                source_seat_id = f"{row_label}:{label}"
                raw_code = seat.get("s")
                normalized = normalize_pvr_status(raw_code)
                status = normalized["seat_status"]
                db.execute(
                    """INSERT OR IGNORE INTO seat_definitions
                    (showtime_id,source_seat_id,row_label,seat_label,seat_category)
                    VALUES(?,?,?,?,?)""",
                    (showtime_id, source_seat_id, row_label, label,
                     seat.get("areaName") or seat.get("category")),
                )
                seat_id = db.execute(
                    "SELECT seat_id FROM seat_definitions WHERE showtime_id=? AND source_seat_id=?",
                    (showtime_id, source_seat_id),
                ).fetchone()[0]
                # Preserve the legacy coarse table for older reports.
                legacy_status = (
                    "available" if status == "available" else
                    "sold_or_taken" if status == "booked" else
                    "unknown"
                )
                db.execute(
                    """INSERT OR IGNORE INTO seat_snapshots
                    (run_id,showtime_id,seat_id,observed_at,seat_status,source_status_code,raw_status_json)
                    VALUES(?,?,?,?,?,?,?)""",
                    (run_id, showtime_id, seat_id, observed, legacy_status,
                     str(raw_code) if raw_code is not None else None,
                     json.dumps(seat, ensure_ascii=False, separators=(",", ":"))),
                )
                db.execute(
                    """INSERT OR IGNORE INTO seat_state_snapshots
                    (run_id,showtime_id,seat_id,observed_at,seat_status,status_evidence,
                     source_status_code,raw_status_json)
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (run_id, showtime_id, seat_id, observed, status,
                     normalized["status_evidence"], normalized["source_status_code"],
                     json.dumps(seat, ensure_ascii=False, separators=(",", ":"))),
                )
                captured += 1
        coverage(db, run_id, platform_id, observed, "seatmap",
                 "verified" if captured else "partial",
                 f"Captured {captured} named seats; only source codes 1 and 2 are classified.",
                 theatre_id, showtime_id)
        return captured
    except pvr.Blocked as exc:
        coverage(db, run_id, platform_id, observed, "seatmap", "blocked", str(exc), theatre_id, showtime_id)
    except Exception as exc:
        coverage(db, run_id, platform_id, observed, "seatmap", "failed", repr(exc), theatre_id, showtime_id)
    return 0


def run(movie: str, show_date: str):
    observed = datetime.now(timezone.utc).isoformat()
    db = connect()
    platform_id, operator_id = seed(db)
    cur = db.execute(
        """INSERT INTO collection_runs(platform_id,collector_name,started_at,status)
        VALUES(?,?,?,'running')""",
        (platform_id, "pvr_inox_tamil_nadu", observed),
    )
    run_id = cur.lastrowid
    cinemas_seen, shows_seen, seatmaps, seats_seen = 0, 0, 0, 0
    errors = []
    try:
        cities = pvr.city_records()
        tn_cities = [
            c for c in cities
            if "tamil nadu" in norm(c.get("state", "")).lower()
            and c.get("type") != "metro_rollup"
        ]
        if not tn_cities:
            raise RuntimeError("PVR city directory returned no city explicitly labelled Tamil Nadu; refusing to guess.")
        # Cinema IDs can appear under overlapping city entries; collect once.
        unique = {}
        for city_rec in tn_cities:
            city = city_rec["name"]
            try:
                for cinema in pvr.list_cinemas(city):
                    unique.setdefault(str(cinema["cinema_id"]), (city, cinema))
            except Exception as exc:
                errors.append(f"directory {city}: {exc}")
                coverage(db, run_id, platform_id, observed, "directory", "failed", f"{city}: {exc}")
        cinemas_seen = len(unique)
        for cinema_id, (city, cinema) in unique.items():
            theatre_id = upsert_theatre(db, operator_id, cinema, city)
            coverage(db, run_id, platform_id, observed, "directory", "verified",
                     f"Listed by PVR city endpoint; source cinema ID {cinema_id}.", theatre_id)
            try:
                shows, error = pvr.day_sessions(city, cinema_id, show_date)
                if error:
                    status = classify_session_error(error)
                    coverage(db, run_id, platform_id, observed, "showtimes", status, error, theatre_id)
                    errors.append(f"{city}/{cinema.get('name')}: {error}")
                    if status == "blocked":
                        break
                    continue
                selected = [s for s in (shows or []) if matches_movie(s.get("film") or s.get("title") or "", movie)]
                coverage(db, run_id, platform_id, observed, "showtimes", "verified",
                         f"Checked {len(shows or [])} sessions; {len(selected)} matched {movie}.",
                         theatre_id)
                for show in selected:
                    token = show.get("token")
                    screen_name = show.get("screen") or "Screen unknown"
                    screen_row = db.execute(
                        "SELECT screen_id FROM screens WHERE theatre_id=? AND canonical_screen_name=?",
                        (theatre_id, screen_name),
                    ).fetchone()
                    if screen_row:
                        screen_id = screen_row[0]
                    else:
                        screen_id = db.execute(
                            """INSERT INTO screens(theatre_id,canonical_screen_name,format,verification_status)
                            VALUES(?,?,?,'source_listed')""",
                            (theatre_id, screen_name, show.get("format") or show.get("experience")),
                        ).lastrowid
                    source_show_id = str(token or f"{cinema_id}|{show.get('date')}|{show.get('time')}|{screen_name}")
                    movie_id = ensure_movie(db, movie, show.get("language"))
                    db.execute(
                        """INSERT INTO showtimes(movie_id,theatre_id,screen_id,platform_id,source_showtime_id,
                        show_date,show_time,language,format,booking_url,first_seen_at,last_seen_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                        ON CONFLICT(platform_id,source_showtime_id) DO UPDATE SET
                        last_seen_at=excluded.last_seen_at,screen_id=excluded.screen_id,booking_url=excluded.booking_url""",
                        (movie_id, theatre_id, screen_id, platform_id, source_show_id,
                         show_date, show.get("time"), show.get("language"), show.get("format"),
                         show.get("booking_url"), observed, observed),
                    )
                    showtime_id = db.execute(
                        "SELECT showtime_id FROM showtimes WHERE platform_id=? AND source_showtime_id=?",
                        (platform_id, source_show_id),
                    ).fetchone()[0]
                    shows_seen += 1
                    coverage(db, run_id, platform_id, observed, "prices", "unavailable",
                             "PVR reference flow inspected so far does not expose verified category/paid-price/fee/offer data.",
                             theatre_id, showtime_id)
                    if token:
                        captured = capture_seats(db, run_id, platform_id, showtime_id, theatre_id, city, token, observed)
                        seats_seen += captured
                        if captured:
                            seatmaps += 1
            except Exception as exc:
                errors.append(f"{city}/{cinema.get('name')}: {exc}")
                coverage(db, run_id, platform_id, observed, "showtimes", "failed", repr(exc), theatre_id)
        db.commit()
        status = "completed" if not errors else ("partial" if cinemas_seen or shows_seen else "failed")
        db.execute(
            """UPDATE collection_runs SET finished_at=?,status=?,cinemas_discovered=?,
            shows_discovered=?,seatmaps_captured=?,error_summary=? WHERE run_id=?""",
            (datetime.now(timezone.utc).isoformat(), status, cinemas_seen, shows_seen,
             seatmaps, "\n".join(errors)[:4000] or None, run_id),
        )
        db.commit()
        print(json.dumps({
            "run_id": run_id, "state": "Tamil Nadu", "movie": movie, "date": show_date,
            "status": status, "cities_in_scope": len(tn_cities), "cinemas_discovered": cinemas_seen,
            "matching_showtimes": shows_seen, "seatmaps_captured": seatmaps,
            "named_seats_captured": seats_seen, "prices_and_offers": "NOT VERIFIED / unavailable",
            "errors": errors,
        }, indent=2))
    except pvr.Blocked as exc:
        db.rollback()
        db.execute(
            "UPDATE collection_runs SET finished_at=?,status='blocked',error_summary=? WHERE run_id=?",
            (datetime.now(timezone.utc).isoformat(), repr(exc), run_id),
        )
        db.commit()
        print(json.dumps({
            "run_id": run_id, "state": "Tamil Nadu", "movie": movie, "date": show_date,
            "status": "blocked", "cinemas_discovered": cinemas_seen,
            "matching_showtimes": shows_seen, "seatmaps_captured": seatmaps,
            "named_seats_captured": seats_seen, "error": str(exc),
        }, indent=2))
    except Exception as exc:
        db.rollback()
        db.execute(
            "UPDATE collection_runs SET finished_at=?,status='failed',error_summary=? WHERE run_id=?",
            (datetime.now(timezone.utc).isoformat(), repr(exc), run_id),
        )
        db.commit()
        raise
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--movie", default="Avengers Doomsday")
    parser.add_argument("--date", default="2026-12-18")
    args = parser.parse_args()
    run(args.movie, args.date)


if __name__ == "__main__":
    main()
