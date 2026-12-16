"""Shared, provider-neutral collection result contract.

Adapters return observations and coverage outcomes. This module does not perform
network access and deliberately distinguishes a complete empty result from a
blocked or incomplete collection.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal

CaptureStatus = Literal[
    "success", "partial", "no_listings", "blocked", "failed", "unavailable"
]
VALID_STATUSES = {
    "success", "partial", "no_listings", "blocked", "failed", "unavailable"
}


@dataclass(frozen=True)
class CollectionResult:
    source_code: str
    status: CaptureStatus
    observed_at: str
    scope: dict[str, Any]
    cinemas_discovered: int | None = None
    shows_discovered: int | None = None
    seatmaps_captured: int | None = None
    price_records_captured: int | None = None
    scope_complete: bool = False
    error_code: str | None = None
    error_message: str | None = None
    evidence: str | None = None
    paid_sales_verified: bool = False

    def __post_init__(self) -> None:
        if not self.source_code.strip():
            raise ValueError("source_code is required")
        if self.status not in VALID_STATUSES:
            raise ValueError(f"Unsupported capture status: {self.status}")
        if not self.scope:
            raise ValueError("scope must describe the requested collection")
        for name in (
            "cinemas_discovered", "shows_discovered",
            "seatmaps_captured", "price_records_captured",
        ):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{name} cannot be negative")
        if self.status == "no_listings" and not self.scope_complete:
            raise ValueError("no_listings requires a successfully completed scope")
        if self.status in {"blocked", "failed", "unavailable"} and self.scope_complete:
            raise ValueError(f"{self.status} cannot claim a completed scope")
        if self.status in {"blocked", "failed", "unavailable"} and not self.error_code:
            raise ValueError(f"{self.status} requires an error_code")
        if self.paid_sales_verified:
            raise ValueError(
                "Paid sales require a separately validated transaction-evidence workflow"
            )

    @classmethod
    def create(cls, source_code: str, status: CaptureStatus,
               scope: dict[str, Any], **kwargs: Any) -> "CollectionResult":
        observed_at = kwargs.pop(
            "observed_at", datetime.now(timezone.utc).isoformat()
        )
        return cls(
            source_code=source_code, status=status, observed_at=observed_at,
            scope=scope, **kwargs
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
