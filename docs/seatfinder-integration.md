# seatfinder integration

Dugout references Ayush Raj Singh Parihar's seatfinder, licensed under MIT. The copyright and licence notice are retained in THIRD_PARTY_NOTICES.md.

## What is integrated

This branch adds an offline adapter for a full District result exported by seatfinder:

- Input: seatfinder seats --platform district --detail full --json output.
- Selection: exact stable show_id is required; duplicate or missing matches fail.
- Output: Dugout's existing show + seat_map import envelope.
- Phase 1 availability: Dugout reports only `available` and `unavailable` in its primary totals. Every non-available seat is counted as unavailable; original normalized/provider status labels remain in each seat and `source_status_counts` for later analysis. `accessible` is treated as available. No unavailable seat is called a paid sale or blocked seat.
- The adapter does not make network requests, log in, book seats, or handle cookies.
- The existing importer records observations and does not claim paid transactions are verified.

## Android / GitHub UI import procedure

1. Obtain a full District JSON export using a permitted seatfinder execution environment. The output must include data.shows[].seat_map.rows.
2. In the Dugout repository, upload that JSON file to data/incoming/.
3. Open Actions -> Import seatfinder District Snapshot -> Run workflow.
4. Enter the uploaded file path and the exact show_id belonging to the desired show.
5. The workflow converts the export, imports it into immutable history and commits the snapshot/diff.

The workflow only processes an uploaded JSON file. It does not run seatfinder against District.

## Why live collection is not enabled here

The repository's source registry records District external integration access as permission-required. The seatfinder project documents its own public-web collection method, but that does not grant Dugout permission to automate District's endpoints. Do not add a live GitHub Actions collector until District authorizes Dugout's client and permitted request pattern.

BookMyShow is deliberately excluded from this adapter. seatfinder's BMS provider uses TLS-profile impersonation and encrypted seat-map handling; Dugout does not adopt those access-workaround features.

## Limitations

- Seatfinder's District parser maps provider codes `0` to `available`, `1` to `booked`, and `1000`, `1001`, `1002` to `accessible`; other codes become `unknown`. Its current District parser does not emit a distinct `held` or `blocked` state. These mappings are provider availability labels, not payment verification.
- District blocked/held distinctions are not represented by the current Seatfinder District status mapping. If a future export explicitly contains `held` or `blocked`, Dugout preserves it; missing distinctions are not invented.
- A seat marked booked is a provider status, not a payment receipt.
- No live capture or successful source connection is implied by this integration.
