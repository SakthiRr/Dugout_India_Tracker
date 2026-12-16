# Phase 2 — PVR/INOX proof-of-concept validation

**Date:** 2026-12-16  
**Scope:** Tamil Nadu PVR/INOX only  
**Current status:** Offline collector checks pass; live seat-map access is still pending.

## Work completed

The existing PVR/INOX collector was reviewed rather than replaced.

Changes made:

- Removed a hard-coded movie release date. A release date is now left NULL unless an authoritative source supplies it.
- Movie records are matched by title and language, so language versions do not overwrite each other.
- Isolated the source seat-code mapping: code 1 = available, code 2 = sold_or_taken, all other/unrecognized values = unknown. The reference implementation documents this mapping as verified against the rendered seat map.
- Distinguished a booking window that is not open (`closed` → `unavailable`) from an upstream block (`blocked`) and a technical failure (`failed`).
- A top-level PVR upstream block is recorded as `blocked`, not a false zero-sales result.
- Added regression tests for movie metadata, language variants, seat status mapping and coverage classification.

No live PVR data was collected by these code changes. Prices, fees, discounts and offers remain unverified and must not be estimated from seat status.

## Automatic checks

GitHub Actions runs the offline test suite on pushes to the code, tests and schema. The two earlier Phase 2 commits passed, and the latest test run should be checked here:

https://github.com/SakthiRr/Dugout_India_Tracker/actions

The latest code test run completed successfully: **17 tests passed** (run [49683029762](https://github.com/SakthiRr/Dugout_India_Tracker/actions/runs/49683029762)). The dedicated PVR workflow is registered and active in GitHub Actions.

A green offline test means the code and schema tests passed. It does not prove that PVR's live endpoint accepted a request.

## Run one live PVR validation from Android

A dedicated manual workflow has been added: **PVR INOX Seat Map Validation**.

1. Open the repository's Actions tab.
2. Select **PVR INOX Seat Map Validation**.
3. Tap **Run workflow**.
4. Enter the movie title and one show date in YYYY-MM-DD format.
5. Run the workflow.

This dedicated workflow does not call BookMyShow or District. The PVR collector scans the Tamil Nadu city directory; it is not limited to Chennai.

If authorized PVR proxy secrets are configured in the repository, the collector can use that configured route. Otherwise it makes the normal direct request from the GitHub runner, which may be blocked. Do not add proxy/fingerprint-evasion services or rotate IPs to defeat a block.

After the run, open the artifact named `dugout-pvr-seatmap-validation` and inspect the PVR log and SQLite database. Check the JSON summary for:

- `cinemas_discovered`
- `matching_showtimes`
- `seatmaps_captured`
- `named_seats_captured`
- `prices_and_offers`

A useful proof requires at least one real matching showtime and a real seat map with stable seat labels. A blocked run, no open booking window, or no matching show is not proof of zero sales.

## Exit criteria for this phase

Do not mark PVR/INOX as operational until a repeatable, permitted live test captures a real show and its individual seats. Price and offer coverage must pass a separate test before those capabilities are marked available.
