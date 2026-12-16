# BookMyShow capture-route review

Updated: 2026-12-16

## Decision

Do not enable an automated BookMyShow collector in Dugout yet. No authorised access route has been established, and no real Dugout seat-map capture has been verified. The UK Cineworld tracker is a separate project and is not changed by this review.

## What was inspected

### 1. BookMyShow-Monitor

Repository: https://github.com/viswanathanTJ/BookMyShow-Monitor

Files inspected:
- `app/bms.py`
- `app/parse.py`
- `.github/workflows/bms-monitor.yml`

What its code demonstrates:
- It calls the web endpoint `/api/movies-data/v4/showtimes-by-event/primary-dynamic`.
- It parses movie/date information, venues, showtimes, session IDs, screen attributes, ticket categories and category-level prices.
- Its category availability values are coarse show/category availability labels (sold out, almost full, filling fast, available), not an individual seat inventory.
- Its GitHub Actions workflow runs every five minutes and installs Playwright Chromium.
- When plain HTTP is challenged, its browser fallback opens the BMS booking page and reads the page's own response; the code also supports a visible browser session for a human challenge.

What it does **not** demonstrate:
- Individual seat IDs and seat-level status.
- A verified sold-versus-held-versus-blocked distinction.
- Per-seat category allocation or a complete seat map.
- Permission for Dugout to automate the undocumented endpoint or browser workflow.

Conclusion: useful reference for show discovery and coarse category availability only. It is not a CineNation-style seat-level sales collector and must not be copied as an automated Dugout integration without permission.

### 2. jagadeeshyarra/boxoffice-data

Repository: https://github.com/jagadeeshyarra/boxoffice-data

The README states that BMS JSON is published from a Chrome extension, while its scheduled GitHub collector indexes existing BMS files. The repository contains historical show-level BMS JSON examples, but the extension source is not present in the inspected repository tree. Its stated gross formula uses seats taken multiplied by a base ticket price and explicitly includes seats on hold.

Conclusion: this proves that a separate browser-side workflow has produced BMS show-level data, but it does not provide a reproducible, licensed, Android-compatible extension or prove paid sales. Do not import its data or copy its code without permission and licence review.

### 3. Seatfinder

Repository: https://github.com/AyushRajSinghParihar/seatfinder

This project documents technical seat-map handling, but the inspected route involves interpreting/decrypting web-client payloads rather than a confirmed official public API. That is not evidence of permission to automate BMS access. Dugout will not adopt anti-bot evasion, fingerprint spoofing, proxy rotation, or access-control workarounds.

## Android and GitHub-only implications

- GitHub Actions can store and process data, but cannot create a legitimate BMS data source by itself.
- The BMS monitor's browser fallback is not a reliable Android-only capture workflow; its GitHub runner is still a datacentre environment and its code explicitly encounters challenges.
- The other project's BMS Chrome-extension source was not found in its public repository tree. Android Chrome also does not provide ordinary desktop Chrome extension support.
- Therefore, no working Android-to-GitHub BMS seat-map capture path is verified today.

## Required gate before a live BMS collector

A BMS collector can be enabled only after all of the following are true:

1. A permitted access route is documented (for example, written provider approval or an authorised partner feed).
2. The approved method returns a real movie, venue and session.
3. A real seat map is captured with seat identifiers and source status values.
4. Category/seat prices are captured from the same show.
5. Held/blocked/unknown states are kept separate from sold; no unavailable seat is automatically counted as a paid sale.
6. Two timestamped captures can be compared to show inventory movement.
7. The provider's rate limits, retention rules and permitted use are recorded.

Until then, BMS remains blocked in `config/source_registry.json`. Do not add a live HTTP/Playwright collector or schedule it in GitHub Actions. Continue only with offline parser/schema tests or authorised source exports.
