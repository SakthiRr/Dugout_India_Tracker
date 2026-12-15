# Booking-platform source audit — Tamil Nadu PVR/INOX

Audit date: 2026-12-16  
Test movie: Avengers: Doomsday  
Test dates: 2026-12-17 and 2026-12-18  
Initial geography: Tamil Nadu

## Decision

Do not replace the PVR/INOX direct collector yet. Add BookMyShow and District as candidate independent providers. Do not treat TicketNew and Justickets as verified sources for PVR/INOX until an actual Tamil Nadu cinema/showtime is observed on those services.

## Findings

### BookMyShow — candidate provider; seat-level implementation exists

- The Chennai movie page resolves Avengers: Doomsday to event code `ET00439706` and lists 17 Dec 2026 as the release date.
- The page currently exposes movie-level offer promotions. These are not proof that the offers apply to every show or seat.
- A public MIT-licensed read-only project, `AyushRajSinghParihar/seatfinder`, implements BookMyShow movie discovery, showtime extraction, seat-map retrieval and parsing. It reads showtime/area price data and parses seat status from the encrypted seat-layout response.
- A second public project, `viswanathanTJ/BookMyShow-Monitor`, documents the current showtime JSON route and seat-category prices/availability. It explicitly warns that Cloudflare blocks datacenter/GitHub Actions IPs.
- Live access from our own Android connection has NOT yet been tested. Do not assume GitHub Actions will work.

### District — strongest candidate; official MCP and read-only implementation exist

- District's official MCP documentation describes movie/showtime search, show prices and seats remaining, live seat maps, promo codes, bank offers and rewards. Guest browsing is documented; account sign-in may be needed for some actions.
- District's Avengers: Doomsday page confirms the movie and 17 Dec 2026 India release. The page describes advance booking and seat selection, but this public page alone does not prove Tamil Nadu PVR/INOX showtimes.
- The public MIT-licensed `seatfinder` project implements District movie search, date-specific sessions, seat-area prices and seat-map status parsing using District's web endpoints.
- District's PVR cinema directory page explicitly lists PVR/INOX as chain inventory and also names TicketNew Cinemas and Justickets Cinemas as separate cinema-chain categories.
- Live Tamil Nadu PVR/INOX showtime and seat-map collection remains unverified in our repository.

### TicketNew — separate booking service; PVR/INOX coverage not verified

- The official TicketNew website and Android app are live. The app listing describes cinema discovery, showtimes, seat selection, ticket prices and offers across 2,000+ cinemas.
- No public developer API documentation or verified unauthenticated seat-map endpoint was found in this audit.
- District's directory names “TicketNew Cinemas”; this is not evidence that TicketNew is a separate upstream API for PVR/INOX or that PVR/INOX sessions are bookable through TicketNew.
- Need a real Tamil Nadu PVR/INOX cinema + movie + date listing before considering it a source.

### Justickets — separate booking service; PVR/INOX coverage not verified

- The official Justickets Android app is live and advertises movie tickets and showtimes across Indian cities.
- No public developer API documentation or verified unauthenticated seat-map endpoint was found in this audit.
- District's directory names “Justickets Cinemas”; this is not evidence that PVR/INOX sessions are bookable through Justickets.
- Need a real Tamil Nadu PVR/INOX cinema + movie + date listing before considering it a source.

## Reusable technical reference

The MIT-licensed `seatfinder` repository has separate read-only provider implementations for BookMyShow and District, plus fixture-based parser tests. It is a stronger starting point than reverse-engineering either service from scratch. Its code is not yet integrated into Dugout India because it must first be tested from the user's Android/mobile connection and its dependencies/data model mapped into our SQLite schema.

Reference: https://github.com/AyushRajSinghParihar/seatfinder  
License: MIT  
Provider source files:
- https://github.com/AyushRajSinghParihar/seatfinder/blob/master/src/seatfinder/providers/bms.py
- https://github.com/AyushRajSinghParihar/seatfinder/blob/master/src/seatfinder/providers/district.py

## Next verification run

Run BookMyShow and District from the user's Android/Termux connection for Chennai, Avengers: Doomsday, 2026-12-17 and 2026-12-18. Start with one show per platform and record:
- cinema and screen identity;
- showtime and language/format;
- seat labels and raw status;
- seat class and displayed price;
- separately exposed offers/discounts;
- response/coverage status and timestamp.

Compare the same PVR/INOX venue across platforms. Preserve unknown statuses; do not equate held/blocked seats with paid sales. No-show/no-data is not zero.

TicketNew and Justickets should be added only after their apps/sites visibly list the same PVR/INOX cinema and a matching show, then their network/data access can be assessed. No bypassing access controls or rate limits.
