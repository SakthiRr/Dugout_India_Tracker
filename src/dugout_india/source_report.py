"""Generate a human-readable and machine-readable source readiness report."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from dugout_india.source_registry import load_registry, source_summary

ROOT = Path(__file__).resolve().parents[2]


def render_markdown(summary: dict) -> str:
    lines = [
        "# Dugout India Tracker - Source Readiness",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"Registered source routes: **{summary['source_count']}**",
        "",
        "| Source | Access | Mode | Seat map | Seat status | Prices | Offers | Next action |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for source in summary["sources"]:
        caps = source["capabilities"]
        def mark(value):
            return "Yes" if value is True else ("No" if value is False else "Unknown")
        lines.append(
            f"| {source['display_name']} | {source['access_status']} | "
            f"{source['access_mode']} | {mark(caps.get('individual_seat_map', 'unknown'))} | "
            f"{mark(caps.get('seat_status', 'unknown'))} | "
            f"{mark(caps.get('category_prices', 'unknown'))} | "
            f"{mark(caps.get('offers', 'unknown'))} | {source['next_action']} |"
        )
    lines += [
        "",
        "## Integrity rules",
        "",
        "- A blocked, permission-required, unavailable or untested source is not a zero-sales result.",
        "- Advertised capabilities are not proof of automated access or permission.",
        "- Seat unavailability is not proof of a paid transaction.",
        "- Only sources with verified access status may be considered for automated collection.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default=str(ROOT / "config" / "source_registry.json"))
    parser.add_argument("--output-dir", default="reports/source-readiness")
    args = parser.parse_args()
    summary = source_summary(load_registry(args.registry))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "source-readiness.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "source-readiness.md").write_text(
        render_markdown(summary), encoding="utf-8"
    )
    print(json.dumps({
        "status": "report_generated",
        "source_count": summary["source_count"],
        "output_files": [
            str(output / "source-readiness.json"),
            str(output / "source-readiness.md"),
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
