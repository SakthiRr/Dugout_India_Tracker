"""Read-only GitHub Actions probe for PVR/INOX listings on BMS and District.

Uses the pinned MIT-licensed seatfinder reference package. No booking, login,
seat holds, or checkout actions are performed.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from seatfinder.config import Config
from seatfinder.service import SeatService, ShowBundle

ROOT = Path(__file__).resolve().parents[3]
REPORT_DIR = ROOT / "data" / "reports"


def is_pvr_inox(show) -> bool:
    refs = getattr(show, "refs", None) or {}
    chain = refs.get("chain", "") if isinstance(refs, dict) else ""
    text = f"{getattr(show, 'venue_name', '')} {chain}"
    return bool(re.search(r"\b(PVR|INOX)\b", text, re.I))


def classify_error(exc: Exception) -> str:
    """Separate upstream access blocks from genuine collector failures."""
    message = f"{type(exc).__name__}: {exc}".lower()
    if any(token in message for token in (
        "blockederror", "http 403", "http 429", "status code 403",
        "status code 429", "forbidden", "too many requests",
        "cloudflare",
    )):
        return "blocked"
    return "probe_failed"


def run(city_name: str, movie_title: str, show_date: str, seat_limit: int) -> dict:
    service = SeatService(
        Config(default_city=city_name, default_movie=movie_title, timeout=25),
        platform="both",
        no_cache=True,
        include_previews=False,
    )
    city, movie = service.resolve(city_name, movie_title)
    bundle = service.fetch_shows(city, movie, show_date)
    all_shows = bundle.shows
    matched = [show for show in all_shows if is_pvr_inox(show)]

    selected = []
    for platform in ("bms", "district"):
        selected.extend([s for s in matched if s.platform == platform][:seat_limit])
    filtered = ShowBundle(
        city=bundle.city,
        movie=bundle.movie,
        date=bundle.date,
        shows=selected,
        warnings=bundle.warnings,
        show_dates=bundle.show_dates,
    )
    seat_results = service.fetch_seats(
        filtered, min_seats=1, limit=None, detail="full"
    ) if selected else []

    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "query": {
            "city": city.name,
            "movie": movie.title,
            "date": show_date,
            "platforms": ["bms", "district"],
        },
        "status": "data_found" if matched else "no_matching_pvr_inox_showtimes",
        "platform_summary": {
            platform: {
                "all_city_showtimes": sum(1 for s in all_shows if s.platform == platform),
                "pvr_inox_showtimes": sum(1 for s in matched if s.platform == platform),
                "seat_maps_attempted": sum(1 for s in seat_results if s.get("platform") == platform),
                "warnings": [
                    w.to_dict() for w in bundle.warnings if w.platform == platform
                ],
            }
            for platform in ("bms", "district")
        },
        "pvr_inox_showtimes": [s.to_dict() for s in matched],
        "seat_map_results": seat_results,
        "limitations": [
            "A showtime with no result is not evidence of zero demand or no cinema.",
            "Seat statuses are platform availability states, not confirmed paid transactions.",
            "Displayed seat/category prices are not necessarily the final paid amount.",
            "Promotional offers and membership/bank discounts are not captured by this probe.",
            "Only up to the configured number of seat maps per platform are requested.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="Chennai")
    parser.add_argument("--movie", default="Avengers: Doomsday")
    parser.add_argument("--date", required=True)
    parser.add_argument("--seat-limit", type=int, default=2)
    args = parser.parse_args()
    if args.seat_limit < 0 or args.seat_limit > 5:
        parser.error("--seat-limit must be between 0 and 5")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        report = run(args.city, args.movie, args.date, args.seat_limit)
    except Exception as exc:
        status = classify_error(exc)
        report = {
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "query": {"city": args.city, "movie": args.movie, "date": args.date},
            "status": status,
            "error": f"{type(exc).__name__}: {exc}",
            "interpretation": (
                "The booking platform blocked this runner. This is not evidence "
                "of no showtimes, no seats sold, or zero sales."
                if status == "blocked" else
                "The probe failed before confirming coverage. Missing data is not zero."
            ),
        }
    output = REPORT_DIR / f"bms-district-{args.date}.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] == "probe_failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
