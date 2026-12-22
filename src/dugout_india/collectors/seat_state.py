"""Conservative, provider-neutral seat-state normalization.

Only explicit provider labels or documented source-code mappings may produce
booked/held/blocked/not-for-sale states. Ambiguous "taken" or "unavailable"
signals remain unavailable_unknown and never count as sales.
"""
from __future__ import annotations

from typing import Any


SEAT_STATES = {
    "available",
    "booked",
    "held",
    "blocked",
    "not_for_sale",
    "unavailable_unknown",
    "unknown",
}


def normalize_seat_state(raw_status: Any) -> dict[str, str]:
    """Return normalized state, evidence grade and original source label."""
    raw = "" if raw_status is None else str(raw_status).strip()
    key = raw.lower().replace("-", "_").replace(" ", "_")

    # District marks these as bookable, but restricted to eligible users.
    # Keep the original label in source_status_code while counting them as available.
    aliases = {
        "available": "available",
        "accessible": "available",
        "open": "available",
        "wheelchair": "available",
        "wheelchair_companion": "available",
        "booked": "booked",
        "sold": "booked",
        "confirmed": "booked",
        "held": "held",
        "hold": "held",
        "reserved_temporarily": "held",
        "blocked": "blocked",
        "house": "blocked",
        "house_seat": "blocked",
        "operator_blocked": "blocked",
        "not_for_sale": "not_for_sale",
        "disabled": "not_for_sale",
        "not_sellable": "not_for_sale",
        "unavailable": "unavailable_unknown",
        "taken": "unavailable_unknown",
        "sold_or_taken": "unavailable_unknown",
        "unavailable_unknown": "unavailable_unknown",
        "unknown": "unknown",
    }
    state = aliases.get(key, "unknown")
    if state == "unknown" and key not in {"", "unknown"}:
        state = "unavailable_unknown"
    evidence = (
        "explicit_source_label"
        if key in aliases and state != "unknown"
        else "unknown"
    )
    return {
        "seat_status": state,
        "status_evidence": evidence,
        "source_status_code": raw or None,
    }


def normalize_pvr_status(raw_code: Any) -> dict[str, str]:
    """Map only the two PVR reference-core codes inspected by the project.

    Code 2 is described as sold-or-taken, so it is deliberately NOT booked.
    """
    if raw_code == 1:
        return {
            "seat_status": "available",
            "status_evidence": "verified_source_code",
            "source_status_code": str(raw_code),
        }
    if raw_code == 2:
        return {
            "seat_status": "unavailable_unknown",
            "status_evidence": "verified_source_code",
            "source_status_code": str(raw_code),
        }
    return {
        "seat_status": "unknown",
        "status_evidence": "unknown",
        "source_status_code": None if raw_code is None else str(raw_code),
    }
