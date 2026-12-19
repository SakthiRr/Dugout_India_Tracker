"""Offline parser for user-saved District seat-map HTML captures.

No network requests are made. Selection is a separate flag; ambiguous
unavailable seats are never promoted to booked or blocked.
"""
from __future__ import annotations

from html.parser import HTMLParser
import re
from typing import Any

_LABEL_ROW = re.compile(r"\brow\s+([A-Za-z0-9_-]+)", re.I)
_LABEL_COLUMN = re.compile(r"\bcolumn\s+([A-Za-z0-9_-]+)", re.I)
_LABEL_PRICE = re.compile(r"\bprice\s+([0-9]+(?:\.[0-9]+)?)", re.I)
_LABEL_AREA = re.compile(r"\bclass\s+([A-Za-z0-9_-]+)", re.I)


def _state(classes: set[str], aria: str) -> tuple[str, str]:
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
    if re.search(r"\b(unavailable|occupied|taken)\b", aria, re.I):
        return "unavailable_unknown", "ambiguous_aria_label"
    if {"occupied", "unavailable", "taken"} & classes:
        return "unavailable_unknown", "ambiguous_css_class"
    return "unknown", "unknown"


class _SeatElementParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.seats: list[dict[str, Any]] = []
        self._current: dict[str, Any] | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): value or "" for key, value in attrs}
        aria = values.get("aria-label", "").strip()
        data_id = values.get("data-seat-id") or values.get("data-seatid")
        has_seat_marker = "data-seat" in values
        classes = set(values.get("class", "").lower().split())
        element_id = values.get("id", "").lower()
        is_seat = bool(
            data_id
            or has_seat_marker
            or "seat" in classes
            or "seat" in element_id
            or re.search(r"\bseat\b", aria, re.I)
        )
        if not is_seat or not aria:
            return

        row_match = _LABEL_ROW.search(aria)
        col_match = _LABEL_COLUMN.search(aria)
        price_match = _LABEL_PRICE.search(aria)
        area_match = _LABEL_AREA.search(aria)
        row = values.get("data-row") or (row_match.group(1).rstrip(".") if row_match else "")
        column = values.get("data-column") or (col_match.group(1) if col_match else "")
        if not row or not column:
            return

        state, evidence = _state(classes, aria)
        selected = (
            "selected-seat" in classes
            or "selected" in classes
            or element_id == "selected-seat"
            or values.get("aria-pressed", "").lower() == "true"
            or bool(re.match(r"^selected\b", aria, re.I))
        )
        price_raw = values.get("data-price") or (price_match.group(1) if price_match else "")
        try:
            price = float(price_raw) if price_raw else None
        except ValueError:
            price = None

        area = values.get("data-area") or (area_match.group(1) if area_match else "")
        self._current = {
            "seat_id": data_id or None,
            "row": str(row),
            "number": str(column),
            "column": str(column),
            "area_name": str(area),
            "price": price,
            "status": state,
            "status_evidence": evidence,
            "selected": selected,
            "source_classes": sorted(classes),
            "source_element_id": values.get("id") or None,
            "source_aria_label": aria or None,
        }
        self._text = []

    def handle_data(self, data: str) -> None:
        if self._current is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "span" and self._current is not None:
            visible_number = "".join(self._text).strip()
            if visible_number:
                self._current["number"] = visible_number
            self.seats.append(self._current)
            self._current = None
            self._text = []


def parse_district_html(html: str, *, show_id: str, captured_at: str) -> dict[str, Any]:
    if not isinstance(html, str) or not html.strip():
        raise ValueError("non-empty saved HTML is required")
    if not show_id:
        raise ValueError("show_id is required")
    parser = _SeatElementParser()
    parser.feed(html)
    parser.close()

    unique: dict[tuple[str, str, str], dict[str, Any]] = {}
    for seat in parser.seats:
        key = (seat["area_name"], seat["row"], seat["column"])
        if key not in unique:
            unique[key] = seat
    if not unique:
        raise ValueError("no seat elements found; capture may not contain rendered seat DOM")

    counts: dict[str, int] = {}
    for seat in unique.values():
        counts[seat["status"]] = counts.get(seat["status"], 0) + 1

    return {
        "schema_version": 1,
        "platform": "district",
        "show_id": str(show_id),
        "captured_at": captured_at,
        "capture_type": "saved_html",
        "seats": sorted(unique.values(), key=lambda s: (s["area_name"], s["row"], s["column"])),
        "summary": {
            "total_seats": len(unique),
            "states": dict(sorted(counts.items())),
            "selected_seats": sum(1 for seat in unique.values() if seat["selected"]),
            "paid_sales_verified": False,
        },
        "warnings": [
            "HTML classes and aria labels are source evidence, not proof of payment.",
            "Selected is a temporary UI flag and does not override availability.",
            "Occupied or unavailable seats are not counted as booked or blocked.",
            "Seat number uses visible label text; column position is retained separately.",
        ],
    }
