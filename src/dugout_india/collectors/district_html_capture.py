"""Offline parser for user-saved District seat-map HTML captures.

No network requests are made. Selection styling is kept separate from the
underlying availability class. Unknown/unavailable states are never promoted
to booked or blocked without an explicit source label.
"""
from __future__ import annotations

from html.parser import HTMLParser
import re
from typing import Any


_LABEL_ROW = re.compile(r"\brow\s+([A-Za-z0-9_-]+)", re.I)
_LABEL_COLUMN = re.compile(r"\bcolumn\s+([A-Za-z0-9_-]+)", re.I)
_LABEL_PRICE = re.compile(r"\bprice\s+([0-9]+(?:\.[0-9]+)?)", re.I)
_LABEL_AREA = re.compile(r"\bclass\s+([A-Za-z0-9_-]+)", re.I)


def _state(classes: set[str]) -> tuple[str, str]:
    """Map only explicit labels; visual selection is deliberately ignored."""
    if "available" in classes:
        return "available", "explicit_css_class"
    if "booked" in classes or "sold" in classes:
        return "booked", "explicit_css_class"
    if "held" in classes or "hold" in classes:
        return "held", "explicit_css_class"
    if "blocked" in classes or "operator-blocked" in classes:
        return "blocked", "explicit_css_class"
    if "not-for-sale" in classes or "disabled" in classes:
        return "not_for_sale", "explicit_css_class"
    if "occupied" in classes or "unavailable" in classes or "taken" in classes:
        return "unavailable_unknown", "ambiguous_css_class"
    return "unknown", "unknown"


class _SeatElementParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.seats: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): value or "" for key, value in attrs}
        aria = values.get("aria-label", "").strip()
        data_id = values.get("data-seat-id") or values.get("data-seatid")
        classes = set(values.get("class", "").lower().split())
        element_id = values.get("id", "").lower()

        # Require seat-specific metadata to avoid interpreting layout wrappers.
        if not aria and not data_id:
            return
        if not (data_id or "seat" in classes or "seat" in element_id or "selected-seat" in element_id):
            return

        row_match = _LABEL_ROW.search(aria)
        col_match = _LABEL_COLUMN.search(aria)
        price_match = _LABEL_PRICE.search(aria)
        area_match = _LABEL_AREA.search(aria)
        row = values.get("data-row") or (row_match.group(1).rstrip(".") if row_match else "")
        number = (
            values.get("data-seat-number")
            or values.get("data-column")
            or (col_match.group(1) if col_match else "")
        )
        if not row or not number:
            return

        state, evidence = _state(classes)
        selected = (
            "selected-seat" in classes
            or element_id == "selected-seat"
            or values.get("aria-pressed", "").lower() == "true"
        )
        price_raw = values.get("data-price") or (price_match.group(1) if price_match else "")
        try:
            price = float(price_raw) if price_raw else None
        except ValueError:
            price = None

        area = values.get("data-area") or (area_match.group(1) if area_match else "")
        self.seats.append({
            "seat_id": data_id or values.get("id") or None,
            "row": str(row),
            "number": str(number),
            "area_name": str(area),
            "price": price,
            "status": state,
            "status_evidence": evidence,
            "selected": selected,
            "source_classes": sorted(classes),
            "source_element_id": values.get("id") or None,
            "source_aria_label": aria or None,
        })


def parse_district_html(
    html: str,
    *,
    show_id: str,
    captured_at: str,
) -> dict[str, Any]:
    """Parse a saved HTML capture into a conservative, reviewable seat map."""
    if not isinstance(html, str) or not html.strip():
        raise ValueError("non-empty saved HTML is required")
    if not show_id:
        raise ValueError("show_id is required")
    parser = _SeatElementParser()
    parser.feed(html)
    parser.close()

    unique: dict[tuple[str, str, str], dict[str, Any]] = {}
    for seat in parser.seats:
        key = (seat["area_name"], seat["row"], seat["number"])
        if key in unique:
            # Keep the first matching element; duplicated responsive markup
            # should not inflate the seat count.
            continue
        unique[key] = seat

    if not unique:
        raise ValueError(
            "no seat elements found; this capture may not contain the rendered seat DOM"
        )

    counts: dict[str, int] = {}
    for seat in unique.values():
        counts[seat["status"]] = counts.get(seat["status"], 0) + 1

    return {
        "schema_version": 1,
        "platform": "district",
        "show_id": str(show_id),
        "captured_at": captured_at,
        "capture_type": "saved_html",
        "seats": sorted(
            unique.values(),
            key=lambda item: (item["area_name"], item["row"], item["number"]),
        ),
        "summary": {
            "total_seats": len(unique),
            "states": dict(sorted(counts.items())),
            "selected_seats": sum(1 for seat in unique.values() if seat["selected"]),
            "paid_sales_verified": False,
        },
        "warnings": [
            "HTML class names are treated as source evidence, not proof of payment.",
            "selected-seat is a temporary selection flag and does not override availability.",
            "Occupied or ambiguous states are not counted as booked or blocked.",
            "Seat elements missing row or column metadata are omitted.",
        ],
    }
