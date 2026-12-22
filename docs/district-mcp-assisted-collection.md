# District MCP assisted collection

## Purpose

This is the first working assisted collection route for Dugout India. ChatGPT uses the connected District app for read-only live collection, then writes a sanitized seat-map envelope to this repository through the connected GitHub integration. The existing GitHub Actions importer converts it into immutable Dugout snapshots and movement reports.

This is **assisted**, not unattended scheduled collection. A user must start each collection in ChatGPT. GitHub Actions does not receive ChatGPT's District login/session.

## Collection sequence

1. Search District for the requested movie/cinema/showtimes operation.
2. Execute read-only showtime lookup and identify the target cinema and session IDs.
3. Execute `consumer.movie_select_seat` for each selected session.
4. Convert the response into the existing Dugout envelope:
   - show metadata
   - provider session ID
   - capture timestamp
   - ticket areas and category prices
   - individual seat row, number, status and price
5. Exclude temporary transaction IDs and all authentication/session credentials.
6. Commit the JSON under `data/incoming/district/`.
7. The `District MCP Seat Map Import` workflow imports new captures, skips snapshots already persisted, and commits immutable snapshots and movement reports.

## Read-only safety

Allowed operations include movie/cinema search, showtimes and `consumer.movie_select_seat`.

Never use `consumer.movie_set_seat`, seat holds, carts, checkout, payment or cancellation operations for tracking.

## Interpretation rules

- A provider status of `sold` is reported as booked/held by the provider; it is not proof of a completed paid transaction.
- `blocked` is counted separately only when District explicitly returns that status.
- Wheelchair and wheelchair-companion statuses are preserved as their own states.
- Category prices are observed ticket prices; convenience fees, discounts and actual paid amounts must not be inferred unless explicitly returned.
- Every capture is a point-in-time observation. Repeated captures are required to measure booking movement.

## Verified pilot

- Movie: Avengers: Doomsday
- Cinema: INOX The Marina Mall OMR, Egatoor, Chennai
- Cinema ID: `1020778`
- Session ID: `94539`
- Show: 23 Dec 2026, 11:20 PM, English, 3D, LASER 4
- Captured seats: 219
- Available: 200
- Provider sold (booked/held): 15
- Wheelchair: 2
- Wheelchair companion: 2
- Category prices: Club ₹250.98; Executive ₹101.74
- Source: connected District MCP, read-only seat-map operation
- GitHub import run: [run #10](https://github.com/SakthiRr/Dugout_India_Tracker/actions/runs/51197900732)
- Snapshot: `data/snapshots/district/94539/2026-12-22T23-28-46-423-00-00.json`

## Current boundary

The District public endpoint returns HTTP 403 from the GitHub-hosted runner in our tests. Do not add proxy rotation, cookie extraction, browser impersonation or access-control workarounds. Unattended collection requires District-approved server-to-server MCP/API access or an official allowlist. Until then, use this assisted ChatGPT-to-GitHub path.
