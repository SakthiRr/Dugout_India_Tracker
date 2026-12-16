# Dugout India Tracker — Parallel Pilot Plan

Updated: 2026-12-16

## Objective

Secure one explicitly authorized cinema data pilot and prove a real, repeatable seat-map capture. A green test suite, public show listing, or unavailable-seat count is not a live booking-data milestone.

## Track A — Platform / ticketing integration

### A1. District

- Status: permission requested; no external GitHub Actions authorization or credentials confirmed.
- Follow-up email to `developers@district.in` has been sent.
- Official MCP documentation describes movie discovery, showtimes, seat prices, seats-left and live seat maps, but says external web apps need District enablement.
- Next: wait for a written response; if approved, obtain the permitted client/auth flow, scope, rate limits and retention terms before implementation.
- Do not treat the ChatGPT connector as authorization for a separate GitHub Actions client.

### A2. CiniCloud

- Status: integration lead only; no API access or pilot approval confirmed.
- User has already emailed the CiniCloud contact previously identified. Do not send a duplicate.
- Next: if no response, use CiniCloud's official discovery-call/contact route and ask for a single-cinema read-only pilot or an authorized export.
- CiniCloud publicly describes cinema management/ticketing software and identifies ARRS Multiplex as a customer; this does not establish API availability for Dugout.

### A3. Vista

- Status: documented APIs exist; tenant access and authorization are controlled by Vista representatives and cinema licensing.
- Next: approach Vista through its official contact route / local representative and request a cinema-sponsored sandbox plus a read-only API user.
- Ask specifically for film, session, seating/seat status, ticket category and price data. No booking, payment, cancellation or customer PII.
- No Vista credentials or permission are currently available.

## Track B — Direct cinema pilot (Kovilpatti shortlist)

All three are independently operated local venues according to public cinema listings. Public listing details are leads only; confirm the correct operator/manager and current contact before relying on them.

1. **Shanmuga Theatre, Kovilpatti** — listed on District; public directory phone: 093849 07689. A second public directory number is 090800 53545. Best first outreach because a phone contact is listed and it is visible on District. Phone numbers are third-party directory listings, not independently verified.
2. **Sathyabama (SBT) Multiplex, Kovilpatti** — listed on BookMyShow; public business listing phone: +91 99943 83751. Ask the operator directly for permission; do not scrape BMS.
3. **Lakshmi Multiplex, Kovilpatti** — listed on District; independent twin-screen venue. No verified direct operator phone identified in this research.

### First-pilot request

Ask the cinema owner/manager for written permission for one selected movie and a limited period. Preferred data path, in order:

1. Operator-provided read-only API or approved export from its ticketing/POS vendor.
2. Operator-generated CSV/JSON seat-map and price snapshots at agreed intervals.
3. A supervised manual export for a one-show proof of concept.

Required fields: cinema/screen, movie, show date/time and session ID, seat identifier, seat category, displayed price, current availability/status, capture timestamp, and source/export identifier.

Do not request customer names, phone numbers, payment details, booking references or other personal data. Do not hold/book/cancel seats. Never infer paid sales from unavailable seats; report only seat-status movement unless the operator provides reconciled transaction evidence.

## Proof-of-live acceptance criteria

A pilot is considered live only after all are true:

- Written authorization and an identified source/export route are recorded.
- One real movie/show is discovered from that authorized source.
- At least two timestamped snapshots are captured for the same show.
- Seat identifiers, categories and displayed prices are preserved with provenance.
- A diff reports changes between snapshots.
- Blocked, missing, partial and unavailable data are kept distinct from zero.
- Tests validate the saved real-source sample; synthetic fixtures are labelled as fixtures.

## Immediate execution order

1. Await District's already-sent follow-up; do not build an unauthorized District client.
2. Contact Shanmuga Theatre as the first local pilot lead; if no response, approach SBT, then Lakshmi.
3. Continue CiniCloud and Vista vendor routes in parallel, without duplicating the CiniCloud email already sent.
4. Implement only the adapter/export format after a cinema or vendor authorizes a concrete data route.
