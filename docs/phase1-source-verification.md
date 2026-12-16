# Phase 1 — Source verification gate

**Audit date:** 2026-12-16  
**Repository:** `SakthiRr/Dugout_India_Tracker`  
**Status:** Research completed; no production source adapter approved yet.

## Verified test evidence

The manual GitHub Actions run for Chennai, Avengers: Doomsday, 2026-12-17 and 2026-12-18 completed its offline tests and reference-package installation. Both live BMS/District probe attempts returned HTTP 403 from the GitHub-hosted runner. The workflow classified these as upstream blocks, not as missing shows or zero sales.

Run: https://github.com/SakthiRr/Dugout_India_Tracker/actions/runs/49677617362

**Decision:** Do not repeat identical direct HTTP probes from GitHub-hosted runners. A successful workflow means the block was handled correctly; it does not mean data was acquired.

## Provider decision matrix

| Provider | Evidence | Current decision |
|---|---|---|
| BookMyShow | Public read-only community implementations demonstrate movie, showtime, category-price and seat-map parsing. GitHub Actions probe returned 403. No official public developer API was verified in this audit. | Candidate. Seek authorized access or an explicitly permitted user-controlled workflow. Do not evade bot controls. |
| District | Official MCP documentation describes showtimes, seat prices, remaining seats, live seat maps and offers. The published MCP manifest says third-party apps are not currently permitted without an integration discussion. A permission request was previously sent to developers@district.in. | Integration on hold pending written permission. Do not implement an unofficial MCP client. |
| PVR INOX | Existing direct-API/reference work is in the repository, but a live permitted end-to-end seat-map result has not been established for the current workflow. | Keep as a candidate; require a successful, permitted live test before marking operational. |
| TicketNew | Published terms prohibit automated access and manual monitoring/copying without prior express written permission. No public developer API was verified. | No scraper or automated browser collector without written permission. |
| Justickets | Public app/site exists, but no public developer API or automated-collection permission was verified. | Investigate operator/POS partnership; no scraper until permission and source fields are confirmed. |
| Cinépolis | No working public seat-map API or permitted integration was verified in this audit. | Unverified; research official partner route. |
| Cinema POS vendors | CiniCloud publicly describes cinema-management, inventory and API integrations, but no third-party research feed or access terms were verified. | Partnership lead only; no assumed access or coverage. |

## Data requirements before approving any adapter

A provider is not considered verified until a permitted live test records:

1. A real movie, cinema, screen, date and showtime.
2. Identifiable seat labels and the source's raw seat status.
3. Seat category and displayed price, where exposed.
4. Collection timestamp, source identifier and response/coverage status.
5. Repeat observations that allow seat identity and status changes to be compared.

A provider may pass showtime discovery but fail seat-map, price, offer or historical requirements. Record each capability separately.

## Non-negotiable interpretation rules

- `available`, `sold_or_taken`, `blocked_or_held` and `unknown` are distinct observations.
- A seat becoming unavailable is not proof of a paid sale.
- Displayed price is not necessarily the final amount paid.
- Offers, discounts, fees and membership benefits must be source-observed; never infer them.
- A 403, timeout, empty response or missing listing is not zero shows, zero seats sold or zero gross.
- No anti-bot bypass, fingerprint spoofing, proxy rotation or unauthorized access.

## Next gate

1. Await District's written integration response.
2. Seek written permission/API or partner access from BookMyShow, TicketNew, Justickets and cinema operators/POS providers.
3. For each permitted source, test one real movie/show and one seat map before building its production adapter.
4. Keep GitHub Actions for offline tests, validation and authorized collection only. Do not enable scheduled collection until a source passes live validation.

**Phase 1 exit condition:** At least one source returns a permitted, repeatable real seat map with stable seat identifiers and category prices. Until then, the project remains in source-verification mode and must not publish live sales totals.
