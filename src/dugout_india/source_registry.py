"""Provider-independent source registry and capability reporting.

The registry records evidence and access boundaries; it does not collect data.
Unknown capabilities stay unknown and blocked sources are never treated as empty.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY = ROOT / "config" / "source_registry.json"

ACCESS_MODES = {
    "official_api", "official_mcp", "public_web", "venue_feed",
    "partner_feed", "manual_import",
}
ACCESS_STATUSES = {
    "verified", "candidate", "blocked", "permission_required",
    "unsupported", "not_tested",
}
CAPTURE_STATUSES = {
    "success", "partial", "no_listings", "blocked", "failed", "unavailable",
}
CAPABILITIES = {
    "showtimes", "individual_seat_map", "seat_status", "category_prices",
    "offers", "paid_sale_proof",
}


def load_registry(path: str | Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_registry(data)
    return data


def validate_registry(data: dict[str, Any]) -> None:
    if data.get("version") != 1:
        raise ValueError("Unsupported source registry version")
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("Registry must contain a non-empty sources list")
    seen: set[str] = set()
    for source in sources:
        code = source.get("source_code")
        if not code or code in seen:
            raise ValueError(f"Missing or duplicate source_code: {code!r}")
        seen.add(code)
        if source.get("access_mode") not in ACCESS_MODES:
            raise ValueError(f"{code}: invalid access_mode")
        if source.get("access_status") not in ACCESS_STATUSES:
            raise ValueError(f"{code}: invalid access_status")
        if not isinstance(source.get("capabilities"), dict):
            raise ValueError(f"{code}: capabilities must be an object")
        unknown = set(source["capabilities"]) - CAPABILITIES
        if unknown:
            raise ValueError(f"{code}: unknown capabilities: {sorted(unknown)}")
        for capability, value in source["capabilities"].items():
            if value not in (True, False, "unknown"):
                raise ValueError(f"{code}: {capability} must be true, false or unknown")
        if not source.get("evidence_note"):
            raise ValueError(f"{code}: evidence_note is required")


def source_summary(data: dict[str, Any]) -> dict[str, Any]:
    sources = data["sources"]
    return {
        "registry_version": data["version"],
        "source_count": len(sources),
        "by_access_status": {
            status: sum(s["access_status"] == status for s in sources)
            for status in sorted(ACCESS_STATUSES)
        },
        "sources": [
            {
                "source_code": s["source_code"],
                "display_name": s["display_name"],
                "access_status": s["access_status"],
                "access_mode": s["access_mode"],
                "capabilities": s["capabilities"],
                "next_action": s["next_action"],
            }
            for s in sources
        ],
        "integrity_rule": (
            "blocked, permission_required, unavailable and not_tested "
            "are not zero listings or zero sales"
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and report Dugout source registry.")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    args = parser.parse_args()
    data = load_registry(args.registry)
    print(json.dumps(source_summary(data), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
