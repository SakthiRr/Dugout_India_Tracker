# Next source strategy — after GitHub runner blocks

Research date: 2026-12-16

## Why the current probe is not the next step

The manual GitHub Actions probe installs the pinned reference package and passes offline tests, but BookMyShow and District return HTTP 403 from the hosted runner. Repeating the same direct HTTP calls from GitHub Actions is not a useful next test. A green workflow only means the block was classified and reported correctly; it does not mean source coverage was achieved.

## District — official integration status

District publishes an official Streamable HTTP MCP endpoint and documentation:

- Endpoint documented by District: https://mcp-server.district.in/v2/mcp
- Documentation: https://studio.district.in/mcp/
- The documentation describes movie discovery, showtimes, cinema details, seat availability/live seat maps, displayed prices and offers.
- Guest read access is described for some browsing functions; account sign-in is needed for account-specific and booking functions.

**Permission boundary:** District's published MCP manifest says third-party applications built on its MCP server are not currently permitted without an integration discussion. Dugout must not build an automated client for the District MCP endpoint unless District gives written permission. Do not test or deploy an unofficial MCP connector as a workaround.

A permission request has been sent to developers@district.in. Await the response before implementing a live District adapter.

## Community project investigation: itsmessk/district-ticket-tracker

Repository: https://github.com/itsmessk/district-ticket-tracker

The repository was inspected on 2026-12-16, including its README, District provider, GitHub Actions workflow and contribution rules.

Verified findings:

- Its README explicitly says District returns HTTP 403 to GitHub Actions runners.
- It lists a PC, Railway and VPS as deployment options, but does not establish that changing hosts grants permission from District.
- Its District provider fetches public-facing movie HTML and parses the embedded Next.js `__NEXT_DATA__` JSON.
- It extracts showtimes and aggregate availability by area/ticket tier (`sAvail` and `sTotal`).
- The inspected parser does not capture individual seat labels/statuses, transaction-level paid prices, convenience fees or offer/discount attribution.
- The project describes itself as a personal notification tool, not a national historical advance-sales database.
- Its contribution rules explicitly prohibit browser-fingerprint spoofing, proxy rotation and evasion of bot protection.

**Dugout decision:** Treat this project as evidence that the GitHub-hosting 403 is a known issue, and as a useful example of failure reporting and parser tests. Do not copy its District HTML scraping provider into Dugout, deploy it to another host to get around the 403, or represent its aggregate tier counts as individual seat-level sales.

## BookMyShow — browser-based alternatives

Two public projects offer useful implementation evidence:

- viswanathanTJ/BookMyShow-Monitor (https://github.com/viswanathanTJ/BookMyShow-Monitor) reads showtimes, seat classes, prices and availability. Its README says the GitHub Actions mode is plain HTTP only and may be blocked by Cloudflare; browser fallback is available when running the application locally.
- Minsamin/movie-monitor (https://github.com/Minsamin/movie-monitor) reports that HTTP clients and Chromium were blocked in its VPS environment, while Playwright Firefox loaded the public page. This is evidence that network/browser context matters, not a guarantee that every browser or host will work.

These are technical references, not official BookMyShow APIs. Respect site terms and rate limits; do not attempt to defeat access controls.

## TicketNew and Justickets — permission and partner route

### TicketNew

TicketNew's currently published terms explicitly prohibit robots, spiders and other automated access, and also prohibit manual monitoring/copying of pages without prior express written permission. They also restrict copying or publicly displaying site content without permission. Therefore, do not build a TicketNew scraper or browser monitor unless TicketNew grants written authorization.

Source: https://ticketnew.com/movies/terms-and-conditions

### Justickets

Justickets' published purchase policy says ticket prices and seating locations are determined by the event provider, and that distribution points generally access the same ticketing system and inventory. This suggests the cinema/operator ticketing system may be a better integration point than scraping the consumer booking site. The reviewed policy page does not provide a public developer API or grant permission for automated collection; that remains unverified.

Source: https://static.justickets.in/purchase_policy.html

### Cinema-management / POS integration lead

CiniCloud's official website describes a cloud cinema-management and ticketing platform with screen management, seat-layout management, scheduling, finance/reporting and ticket inventory distributed through multiple channels. It advertises API integrations with other platforms and a partner/contact route. Its public operator plans are priced for cinemas and include per-ticket fees; those are not a suitable purchase for Dugout. The only sensible route to explore is a no-cost or non-commercial read-only data partnership, if CiniCloud is willing. No public developer API documentation or third-party research access has been verified.

Source: https://www.cinicloud.com/

**Preferred long-term route:** obtain read-only data partnerships with cinema operators or their ticketing/POS vendors. An authorized operator-side feed could potentially provide the same inventory across multiple booking channels and may be more useful for accurate prices and seat states than any single consumer aggregator. Coverage, fields, commercial terms and retention rights must be confirmed in writing.

## Safe alternatives and next sequence

1. Await District's written response. If approved, implement only the explicitly permitted read-only interface and validate the returned fields before storing normalized data.
2. If permission is denied or unavailable, mark District direct integration as unavailable. Retain the raw JSON importer only for data obtained through a workflow District authorizes.
3. For BookMyShow, investigate official/partner access or a permitted user-controlled browser workflow. Do not use browser fingerprint spoofing, proxy rotation or anti-bot evasion.
4. Continue evaluating TicketNew, JustTickets and direct cinema-operator sources independently. Verify each source's terms, coverage and actual fields before implementing an adapter.
5. Keep GitHub Actions for tests, manual orchestration and reporting; do not repeat identical blocked requests or treat a different hosting provider as permission.
6. Build adapters only after a real response has been validated. Preserve raw seat states and unknowns; unavailable/held/blocked seats are not confirmed sales. Missing data is never zero.
7. Continue manual runs only. No scheduled collectors or dashboard until source adapters pass live validation.

## Current decision

- District official MCP: documented read features; third-party integration permission not established; permission request sent; live integration on hold.
- District community tracker: confirms GitHub Actions 403; uses page-embedded JSON and aggregate area availability; not sufficient for Dugout's individual-seat and pricing requirements; not adopted.
- BookMyShow: community browser implementations exist, but any Dugout workflow must be permitted and must not evade access controls.
- TicketNew: no automated collection until written permission, due to explicit restrictions in its published terms.
- Justickets: no public API or automated-access permission verified; investigate cinema/operator-side integrations instead.
- CiniCloud: potential theatre-management/POS partnership lead only; coverage and API access unverified.
- No new live sales or seat data was captured by this research.

## District raw JSON intake

The repository includes a safe raw JSON intake utility at `src/dugout_india/collectors/district_import.py`. It:

- accepts a JSON export obtained through an authorised, permitted workflow;
- rejects common credential fields such as access tokens, passwords, OTPs and cookies;
- stores the original payload with a SHA-256 digest and capture timestamp;
- marks it `unreviewed` and creates no normalized showtime, seat, price or sales records;
- ignores duplicate payloads.

This is an import/validation layer, not a live District connector. Only after written permission and a validated response format should a read-only live adapter and field mapper be implemented. Never use seat holds, booking, payment or cancellation operations for tracking.
