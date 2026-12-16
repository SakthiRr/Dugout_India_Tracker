# Next source strategy — after GitHub runner blocks

Research date: 2026-12-16

## Why the current probe is not the next step

The manual GitHub Actions probe successfully installs the pinned reference package and passes offline tests, but BMS and District return HTTP 403 from the hosted runner. Repeating the same direct HTTP calls from GitHub Actions is not a useful next test. A green workflow only means the block was classified and reported correctly; it does not mean source coverage was achieved.

## District — official MCP is now a candidate read-only source

District publishes an official Streamable HTTP MCP endpoint:

- Endpoint: https://mcp-server.district.in/v2/mcp
- Documentation: https://studio.district.in/mcp/
- The official documentation says users may start as a guest; mobile-number/OTP sign-in is needed for booking and account-specific functions.
- Documented movie read capabilities include showtimes, seat prices, seats remaining, cinema details, live seat maps, and ticket offers (including promo codes, bank offers and rewards).
- The documented task flow distinguishes read operations (search, execute) from actions (act, pay, cancel_payment).

### Tracker safety boundary

For Dugout India, use only documented read-only discovery and inspection operations. Do not invoke seat holds, bookings, payments, cancellations, or any other state-changing action. Do not store credentials or OTPs in the repository. Guest browsing should be tested first.

### Validation still required

Before writing a District adapter, manually validate one known Chennai movie/date/show and confirm the returned data includes:
- stable cinema and screen identifiers;
- showtime, language and format;
- individual seat labels and raw availability states;
- seat category and displayed price;
- offer eligibility/details, if exposed without checkout;
- pagination/coverage behaviour and timestamps.

The official feature list is promising but does not yet prove every field is available to a guest, nor that the MCP response can be exported automatically into the SQLite tracker. Do not infer paid tickets from unavailable seats.

## BookMyShow — browser-based alternatives

Two public projects offer useful implementation evidence:

- viswanathanTJ/BookMyShow-Monitor (https://github.com/viswanathanTJ/BookMyShow-Monitor) reads showtimes, seat classes, prices and availability. Its README says the GitHub Actions mode is plain HTTP only and may be blocked by Cloudflare; browser fallback is available when running the application locally.
- Minsamin/movie-monitor (https://github.com/Minsamin/movie-monitor) reports that HTTP clients and Chromium were blocked in its VPS environment, while Playwright Firefox in a browser-like environment loaded the public page. This is evidence that network/browser context matters, not a guarantee that every browser or host will work.

These are technical references, not official BookMyShow APIs. Respect site terms and rate limits; do not attempt to defeat access controls.

## Recommended sequence

1. Test District's official MCP as a guest through a supported ChatGPT custom connector, if the user's account exposes that setting. First ask only for showtimes, seat map, prices and offers; do not book or hold anything.
2. If the connector is unavailable, do not send the user back to Termux or ask them to repeat blocked GitHub runs. Keep District marked as unverified until a permitted way to access its read data is available.
3. For BookMyShow, keep GitHub Actions as an orchestration/reporting environment, not the browser source. A browser-based collector needs a permitted browser running in an appropriate user-controlled environment; hosted GitHub runners are not assumed to have the same access.
4. Build adapters only after a real response has been validated. Preserve raw status values and unknowns; unavailable/held/blocked seats are not confirmed sales. Missing data is never zero.
5. Continue manual runs only. No scheduled collectors or dashboard until the source adapters pass live validation.

## Current decision

- District official MCP: promising, guest read access documented, live tracker integration unverified.
- BookMyShow browser collector: promising community implementations, hosted GitHub runner access remains unsuitable/unverified.
- TicketNew and Justickets: remain unverified for the current PVR/INOX pilot.
- No new live sales or seat data was captured by this research.


## Integration permission boundary (updated 2026-12-16)

District's published MCP manifest states that third-party apps built on District MCP are not currently permitted and asks developers to contact District for integration discussions. Therefore Dugout must not create an automated client that calls the District MCP endpoint unless District grants permission.

The tracker now has a safe raw JSON intake module at `src/dugout_india/collectors/district_import.py`. It:
- accepts a JSON export obtained through an authorised, permitted workflow;
- rejects common credential fields such as access tokens, passwords, OTPs and cookies;
- stores the original payload with a SHA-256 digest and capture timestamp;
- marks it `unreviewed` and creates no normalized showtime, seat, price or sales records;
- ignores duplicate payloads.

This is an import/validation layer, not a live District connector. The next external step is to request written integration permission from `developers@district.in`. Only after permission and a validated response format should a read-only live adapter and field mapper be implemented. Never use seat holds, booking, payment or cancellation operations for tracking.
