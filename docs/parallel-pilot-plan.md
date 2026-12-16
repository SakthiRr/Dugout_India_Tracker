# Dugout India Tracker — Revised Parallel Access Plan

Updated: 2026-12-16

## Strategic change

Direct independent-cinema outreach is no longer the primary plan. It is unlikely that cinema owners will share internal seat-level booking data with an unknown project. Do not spend time calling local theatres unless the user later chooses that route.

The project will pursue existing platform/vendor integration channels and learn from maintainers of working trackers. A maintainer's scraper or personal access is not transferable authorization, and a public repository is not a data feed.

## Track 1 — Official platform access

### District
- Follow-up to developers@district.in has been sent.
- Official MCP documentation describes movie discovery, showtimes, seat prices, seats-left and live seat maps, but external web apps require District enablement.
- Wait for written approval and an approved client/auth flow before building a GitHub Actions client.
- The ChatGPT District connector does not authorize Dugout's independent GitHub Actions collector.

### CiniCloud
- Initial email has already been sent; do not duplicate it.
- Next route: official discovery-call/contact channel, asking whether CiniCloud offers a documented read-only API, partner export, or data-sharing programme for a tracker.
- No API access or approval is confirmed.

### Vista / India integration partner
- Vista documents integration APIs for films, sessions and seating; tenant access and licensing are controlled by Vista and the cinema.
- Ask for an integration partner conversation and a sandbox/read-only API route that can be sponsored by an existing tenant.
- No credentials or permission are confirmed.

## Track 2 — Existing tracker maintainers (technical collaboration, not data access)

Contact maintainers to ask how they validate their source access, whether they know of an authorized public/partner feed, and whether they are open to a technical discussion. Do not ask for cookies, tokens, private credentials, anti-bot workarounds or raw customer data.

1. **BookMyShow Monitor** — https://github.com/viswanathanTJ/BookMyShow-Monitor
   - README documents showtimes, seat-class prices and availability, plus a REST API for its own running instance.
   - It explicitly says plain HTTP GitHub Actions runs can be blocked by Cloudflare and that its browser fallback is local Chromium; it says a home connection is needed.
   - Useful for understanding monitoring/state-diff architecture, but its local REST API is not a shared public data service and its GitHub Actions mode is not a dependable Dugout source.

2. **District Ticket Tracker** — https://github.com/itsmessk/district-ticket-tracker
   - README says District is the supported source, but GitHub Actions is blocked (403); cloud-host IP ranges may also fail.
   - It is a personal notification tool, not a reusable live data API.
   - Useful for failure-state handling and change alerts; not a reliable GitHub-hosted source for Dugout.

3. **Madanapalle Theatre Collection Tracker** — https://github.com/sathvikm9/Madanapalle
   - README describes real seat/category capture and an audit trail, but relies on an always-on local Chrome extension/agent for final captures; GitHub Actions is not used for the final-minute job.
   - Its successful architecture depends on an always-on local computer, which does not fit Dugout's Android-only operating constraint.
   - Repo has no declared licence; do not copy code without permission. Ask maintainer only about architecture and authorized source route.

4. **Seatfinder** — https://github.com/AyushRajSinghParihar/seatfinder
   - MIT-licensed read-only CLI with BMS and District seat-map parsing.
   - README documents TLS fingerprint rotation and proxy support for BMS. Dugout will not copy or use those bypass techniques.
   - Useful only as a reference for output schema and parser/test structure; technical feasibility does not grant source authorization.

## Track 3 — Data acquisition model compatible with Android + GitHub

Prioritize options that do not require the user to keep a PC or phone running:

1. Written partner API / authorized data export from District, CiniCloud, Vista or another ticketing/POS provider.
2. An existing tracker operator offers a documented, permitted feed/API and explicitly authorizes Dugout to consume it.
3. A public, provider-authorized downloadable dataset or scheduled export with clear reuse rights.

If none exists, mark the source blocked/permission-required. Do not disguise a blocked source as live, use an unapproved scraper, or build more empty infrastructure.

## Proof-of-live acceptance criteria

- Written permission or clear published authorization for the exact data route.
- One real movie/show response from that route.
- Two timestamped captures of the same show.
- Seat IDs, categories, prices and statuses retained with source provenance.
- A repeatable diff between snapshots.
- Missing, blocked, partial and unavailable states kept distinct from zero.
- Paid sales claimed only when supported by transaction-level or provider-reconciled evidence.

## Immediate execution order

1. Wait for District's already-sent follow-up.
2. Pursue CiniCloud and Vista official integration routes in parallel.
3. Open technical discussions with the four tracker maintainers above, focusing on authorized source access and Android/GitHub-compatible deployment.
4. Build no new provider collector until one concrete authorized feed or export is available.
