# BookMyShow Android seat-map validation

Date: 2026-12-16

## Test target

- Movie: Avengers: Doomsday
- City: Chennai
- Cinema: INOX: The Marina Mall, OMR
- Show date: 2026-12-17
- Observed showtimes: 8:40 PM and 11:50 PM
- Screenshot-selected show: 11:50 PM
- Visible ticket categories: Executive ₹61.74; Club ₹210.98

## What the user-provided screenshot establishes

The BookMyShow Android app visibly renders an individual seat layout, row labels A–K, seat numbers, category labels/prices, and a legend for Available, Selected and Sold. Green outlined seats are available; solid green denotes selected; grey denotes sold according to the app legend.

This is a manual UI observation for one show. It does not prove that a third-party program can retrieve the same data, that grey seats represent paid transactions rather than other inventory states, or that seat status is available through an authorized export/API.

## Pricing treatment

- Seat/category base ticket price is recorded separately.
- Convenience fee is a booking/platform charge added when tickets are placed in the booking.
- Applicable taxes are separate when itemized.
- Cinema ticket gross must exclude platform convenience fees and unrelated platform charges.
- Customer payable is a separate checkout total.
- Never infer a per-seat convenience fee allocation unless checkout explicitly provides it.

## Capture fields for a future permitted integration

- source, movie/event ID, city, cinema/venue ID and name
- show/session ID, show date/time, language and format
- capture timestamp and timezone
- seat row, seat number and stable seat identifier if provided
- displayed seat state exactly as supplied by the source
- normalized state: available / selected / sold_label / blocked / unknown
- category/area and base ticket price
- platform fee and tax components as separate booking-level values
- source payload/version and capture method

Do not normalize sold_label into paid_sold. Keep paid_sale_proof=false unless the source explicitly confirms paid transactions. Unknown, blocked and unavailable must remain distinct.

## Android/GitHub feasibility

- The user's Android app can display the seat map, but a screenshot is a visual record, not a structured machine-readable seat inventory feed.
- GitHub Actions runs remotely and cannot read the user's live app screen or authenticated app session.
- Chrome for Android does not support desktop Chrome extensions. A Chromium Extensions developer-relations response dated 2026-10-13 says there are still no plans to add extension support to Chrome for Android: https://groups.google.com/a/chromium.org/g/chromium-extensions/c/tCUm3kceybk
- A third-party Android browser with extension support would still not create provider permission or guarantee compatibility with a BMS extension.
- The reviewed BMS Monitor implementation uses an undocumented showtimes endpoint and a browser fallback for challenged requests; it does not provide Dugout's verified individual-seat history or establish authorization. Do not reproduce it.
- BookMyShow's public terms page was reviewed: https://in.bookmyshow.com/terms-and-conditions. No permission for Dugout's automated collection has been obtained. Normal app visibility is not permission for automated extraction or commercial reuse.

## Decision

1. Keep automated BMS collection disabled.
2. Do not use undocumented endpoints, challenge workarounds, payload decryption, proxies, fingerprint spoofing or access-control circumvention.
3. Preserve this screenshot as manual evidence only; do not create synthetic sales rows from it.
4. The next viable automated step requires a documented permitted route: written approval, an authorized partner feed, or a provider-supplied export with reuse/retention terms.
5. Once a permitted route exists, validate one show with two time-separated snapshots and compare seat-level deltas before enabling collection.

## UK tracker isolation

No changes to the existing Dugout UK Cineworld repository or workflow are part of this work.
