"""Stable show-slot and session-revision identity helpers.

A cinema can replace a session while keeping the same venue, date and start
time. Keep the slot identity separate from the provider session revision so a
replacement is not double-counted as a second show.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import json


def _required(value: str, field: str) -> str:
    result = str(value or "").strip()
    if not result:
        raise ValueError(f"{field} is required")
    return result


def _iso_date(value: str) -> str:
    raw = _required(value, "show_date")
    try:
        parsed = date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("show_date must be YYYY-MM-DD") from exc
    if parsed.isoformat() != raw:
        raise ValueError("show_date must be YYYY-MM-DD")
    return raw


def _iso_datetime(value: str) -> str:
    raw = _required(value, "starts_at")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("starts_at must be an ISO-8601 datetime") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("starts_at must include a timezone offset")
    return parsed.isoformat()


@dataclass(frozen=True)
class ShowIdentity:
    venue_id: str
    show_date: str
    starts_at: str
    provider_session_id: str
    provider_event_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "venue_id", _required(self.venue_id, "venue_id"))
        object.__setattr__(self, "show_date", _iso_date(self.show_date))
        object.__setattr__(self, "starts_at", _iso_datetime(self.starts_at))
        object.__setattr__(
            self, "provider_session_id",
            _required(self.provider_session_id, "provider_session_id"),
        )
        object.__setattr__(
            self, "provider_event_id",
            _required(self.provider_event_id, "provider_event_id"),
        )

    @property
    def slot_key(self) -> str:
        """Identity of the scheduled venue/time slot, independent of revision."""
        return json.dumps(
            [self.venue_id, self.show_date, self.starts_at],
            ensure_ascii=False, separators=(",", ":"),
        )

    @property
    def revision_key(self) -> str:
        """Identity of the exact provider session occupying the slot."""
        return json.dumps(
            [self.venue_id, self.show_date, self.starts_at,
             self.provider_session_id, self.provider_event_id],
            ensure_ascii=False, separators=(",", ":"),
        )


def classify_slot_change(
    previous: ShowIdentity | None,
    current: ShowIdentity | None,
) -> str:
    """Classify one slot transition without treating missing data as removal.

    Call with current=None only after the source confirms a complete schedule
    for that venue/date. A failed or partial discovery must not call this as a
    removal.
    """
    if previous is None and current is None:
        raise ValueError("At least one of previous or current is required")
    if previous is None:
        return "added"
    if current is None:
        return "removed"
    if previous.slot_key != current.slot_key:
        raise ValueError("Cannot compare different show slots")
    if previous.revision_key == current.revision_key:
        return "unchanged"
    return "replaced"
