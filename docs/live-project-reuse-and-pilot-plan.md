# Live BMS + District Project Reuse Audit

Date: 2026-12-16

## Decision

Reuse proven open-source components where their licences permit it, but do not blindly copy transport workarounds or claim that undocumented endpoints are approved integrations. The first implementation target is a read-only, one-city, one-movie pilot with repeat snapshots. GitHub Actions must report provider failures as unavailable data, never as zero sales.

## Audited projects

### 1. seatfinder — MIT

Repository: https://github.com/AyushRajSinghParihar/seatfinder

Verified:
- Public repository; GitHub metadata reports MIT licence.
- Supports BookMyShow and District.
- Documents individual seat maps, per-seat states (available, accessible, booked, held, unknown), area/category prices, stable show IDs, JSON output and NDJSON watch snapshots.
- District uses a public seat-layout JSON response.
- BMS seat-map data is an encrypted AES-CBC payload parsed by the project.
- Tests include captured BMS and District fixtures.

Reuse decision:
- MIT-licensed parsing, data models, stable identifiers, JSON contract and offline fixtures can be adapted with attribution and preservation of the MIT copyright/licence notice.
- Do not port TLS-profile rotation, proxy rotation, or other anti-bot/access-control workarounds.
- Do not assume undocumented API access is approved. Keep live BMS transport disabled until a compliant access route is confirmed.
- District transport may be evaluated separately, at conservative human-paced rates, with immediate stop on 403/429 or other access denial. No retries intended to defeat a block.

### 2. ticket-monitoring — MIT

Repository: https://github.com/aculix/ticket-monitoring

Verified:
- Public repository; LICENSE is MIT.
- Separate src/providers/bookmyshow.js and src/providers/district.js.
- Provider-specific parsing is isolated from common monitoring/state logic.
- District provider returns show/session IDs, show time, format, overall availability and area-level price/availability totals.
- BMS provider returns show/session IDs and category-tier labels/prices, but explicitly does not return exact seat counts.
- Its core value is provider separation, health/failure state, stable session deduplication and explicit handling of closed vs broken checks.
- This is a showtime/availability alert project, not a seat-level sales-history collector.

Reuse decision:
- Adapt its MIT-licensed provider adapter pattern, failure-state model, session deduplication and tests.
- Do not treat its BMS showtime response as seat-level data.
- Do not use its BMS TLS impersonation or proxy workaround path.
- Keep its polling cadence conservative; do not increase frequency or run parallel copies.

### 3. Madanapalle Theatre Collection Tracker — no licence declared

Repository: https://github.com/sathvikm9/Madanapalle

Verified:
- Production-oriented design for multiple named theatres.
- Chrome agent captures seat maps; Worker/D1 stores snapshots, schedule revisions and audit logs.
- It explicitly separates backup/final captures, retries, durable local outbox, and provider failures.
- It documents the risk that unavailable seats can include holds or operational blocks.
- GitHub repository metadata reports no declared licence.

Reuse decision:
- Use as an architectural reference only. Do not copy or redistribute its source code unless the author grants permission or a suitable licence is added.
- Its always-on desktop Chrome agent is not directly compatible with this Android-only/GitHub-managed setup.

## Dugout pilot architecture

1. Provider discovery: use only documented/approved or otherwise permitted read-only access. One provider failure must not stop the other.
2. Seat-map parser: adopt the MIT-licensed seatfinder schema concepts and fixture-driven parser tests, with attribution. Preserve raw seat state as available, accessible, booked, held, or unknown.
3. Snapshot store: write timestamped JSON snapshots to the existing Dugout database/output path; never overwrite prior snapshots.
4. Sales accounting: unavailable/booked/held seats are not automatically verified paid sales. Keep booked_or_unavailable separate from verified_paid; paid-sale proof remains false unless the source explicitly supplies it.
5. Gross: calculate a transparent estimate from seat/category counts and listed base prices only when category allocation is known. Exclude convenience fees; record taxes/fees separately when itemized. Label estimated gross, not confirmed collection.
6. Diff: compare stable show ID + seat ID across snapshots and report state transitions, not just aggregate counts.
7. Failure semantics: 403, 429, timeout, parse failure, missing session and empty result are distinct outcomes. None may be converted to zero seats or zero gross.
8. Pilot acceptance: one real show, complete seat map, category prices, raw statuses, timestamp, then a second successful capture showing a valid diff. No nationwide expansion before this passes.

## Current access boundary

- No live Dugout BMS or District seat-level capture has yet been verified.
- The BMS customer-app screenshot confirms visible customer UI only, not an automated feed or paid-sale proof.
- Do not modify the existing UK Cineworld tracker.
- Do not add a scheduled live collector until the pilot's permitted transport path is verified.

## Immediate implementation sequence

1. Port the MIT-licensed normalized seat-state model and offline parser fixtures from seatfinder into Dugout, retaining attribution.
2. Port the MIT-licensed provider-isolation and failure-state pattern from ticket-monitoring.
3. Run parser tests against supplied fixtures only; do not make live network calls from the test suite.
4. Evaluate District live read-only connectivity as a separate, low-frequency pilot. If access is denied, stop and record blocked.
5. Keep BMS live transport disabled until a compliant access path is available; do not copy anti-bot workarounds.
6. Once a permitted pilot works twice, add the collector to GitHub Actions and preserve snapshots.
