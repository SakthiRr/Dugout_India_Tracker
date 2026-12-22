# District MCP capture and snapshot workflow

## What is now supported

- District seat maps are captured through the connected, read-only District MCP operation `consumer.movie_select_seat` in ChatGPT.
- Each capture is saved as a JSON envelope under `data/incoming/district/`.
- A GitHub Actions workflow imports new envelopes into the existing immutable history engine.
- The existing engine writes timestamped full seat snapshots and per-seat diffs under `data/snapshots/district/` and `data/diffs/district/`.
- District `sold` is retained as the provider label and normalized to `booked` for observed-state reporting. This is not proof of a completed payment.
- District `wheelchair` and `wheelchair_companion` seats are bookable only for eligible users; they count as available while their original labels remain preserved.
- `blocked` stays distinct from sold/booked. No blocked state is inferred from a seat simply disappearing.

## Important connection boundary

The District MCP connection is authenticated inside ChatGPT. GitHub Actions does not inherit that connection or its credentials, and this workflow does not call District's private API. A live capture must first be obtained through the connected District MCP read-only operation; once its JSON envelope is committed to `data/incoming/district/`, GitHub Actions automatically normalizes, stores and diffs it.

This is deliberately not described as an unattended live poller. Do not copy ChatGPT connector tokens, cookies, or temporary transaction identifiers into GitHub.

## Capture envelope

Each file contains:
- `show`: movie, city, cinema, show start, screen, format, language and session ID.
- `seat_map`: platform, session ID, capture timestamp, category prices/counts and rows of individual seats with source status.

The adapter uses a composite area code (provider area code plus area number) so repeated labels such as Club in different seating areas do not collide. The transient `tempTransId` returned by District is intentionally excluded.

## Run

Adding a new JSON file under `data/incoming/district/` triggers **District MCP Seat Map Import**. The action skips captures that already have a corresponding immutable snapshot, imports new captures, generates diffs against the prior snapshot for that show, and commits the resulting history.

The same action can also be run manually from Actions. It processes every unimported capture currently in the incoming folder.

## Accounting and evidence limits

- `sold` means District reports the seat as already booked or held by someone else. It is not proof of paid ticket sales.
- Category price × observed booked seats is only a base-price estimate, not verified gross or customer payable.
- Convenience fees, discounts, taxes and payment completion are not established by a seat map.
- Full seat-level source statuses are retained so later changes can be audited.
