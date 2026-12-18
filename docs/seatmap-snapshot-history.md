# Seat-map snapshot and history layer

This is the first code port/adaptation step from the public reference projects.

## What is implemented

- A normalized snapshot builder for full seatfinder-style seat-map JSON.
- Stable seat identity: area code + row + seat number.
- Separate counts for available, booked status, held, blocked, not-for-sale, unavailable-unknown and unknown seats.\n- Per-seat evidence grade and original provider status label.\n- Raw source seat-map payload retained in the snapshot for later re-mapping.
- A per-seat price field where the source supplies one.
- A clearly labelled booked-status price estimate; this is not verified paid gross.
- Snapshot-to-snapshot seat transition reporting.
- Immutable JSON persistence under `data/snapshots/<platform>/<show-id>/` and automatic diff files under `data/diffs/<platform>/<show-id>/`.
- Offline tests for state separation, transitions, unknown states, and mismatched show IDs.

Implementation: `src/dugout_india/collectors/seatmap_history.py` and shared normalizer `src/dugout_india/collectors/seat_state.py`.\n\nThe canonical SQLite table for detailed states is `seat_state_snapshots`; the legacy `seat_snapshots` table remains for backwards compatibility.

Tests: `tests/test_seatmap_history.py`

## Example use

```python
from dugout_india.collectors.seatmap_history import (
    build_seat_snapshot,
    diff_seat_snapshots,
)

first = build_seat_snapshot(show_metadata, first_full_seat_map)
second = build_seat_snapshot(show_metadata, second_full_seat_map)
movement = diff_seat_snapshots(first, second)
```

The full seat map passed to the builder must include `platform`, `show_id`,
and rows containing named seats with a source status. The functions do not make network requests. `persist_seat_snapshot(snapshot, data_dir='data')` writes a new timestamped snapshot without overwriting an earlier capture and creates a diff against the latest previous snapshot for that show.

## Accounting rules

- `booked` is an observed provider state, not proof of a paid transaction.
- `held`, `blocked`, `not_for_sale` and `unavailable_unknown` are separate and are not included in the booked-status price estimate.\n- Ambiguous provider states such as `taken` and `sold_or_taken` are normalized to `unavailable_unknown`, never to booked.\n- `blocked` is assigned only when the provider explicitly identifies the seat as blocked (or a documented source code has been verified). Persistence across snapshots alone is not proof of a block.
- `unknown` is never counted as booked.
- `paid_sales_verified` is always false.
- The estimate sums listed base seat prices for seats whose observed state is
  exactly `booked`; it excludes convenience fees and is not a cash collection
  figure.
- A seat appearing or disappearing from the map is reported as added/removed,
  not automatically treated as sold/refunded.

## Current limitation

The snapshot/history layer is implemented and tested offline. It is not yet
wired to a live provider collector or persistent scheduled capture. The existing
PVR live workflow remains disabled, BMS live transport remains disabled, and
District live access is not enabled by this change. Do not interpret the passing
offline tests as a live-data result.

## Next acceptance test

Once a permitted provider feed is available, capture the same show twice,
persist both immutable snapshots, and publish the diff. Acceptance requires
a complete seat map on both captures, stable show and seat identifiers,
category prices where supplied, and explicit provider/coverage status.
