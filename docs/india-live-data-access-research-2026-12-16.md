# India Live Cinema Data Access Research — 16 December 2026

## Objective

Find a lawful, practical source for movie-specific advance-booking snapshots in India, including showtimes, individual seat status, ticket-category prices, and repeatable history. The Dugout tracker is not a general showtime-discovery product.

## Findings

### 1. BookMyShow Partner — strongest official sales-reporting lead, but gated

The official BookMyShow Partner app listing says access is restricted to registered BookMyShow partners. It advertises real-time ticket sales and revenue, show-wise/movie-wise reports, seat details, and each show's sales status.

- Listing: https://play.google.com/store/apps/details?id=com.bookmyshow.partner
- Support listed: techdesk@bookmyshow.com; +91 22 3989 5050
- This is evidence that BMS has partner-facing sales reporting. It is **not** evidence of an open API, independent-publisher eligibility, downloadable export, or permission to redistribute the data.
- Dugout currently has only the regular customer app. Do not attempt partner login or partner-only endpoints without authorized partner credentials.

### 2. MovieClicks — relevant cinema-management integration lead

MovieClicks describes itself as cinema-management/ticketing software. Its site says it integrates with ticketing channels, and an October 2026 industry report describes a completed MovieClicks–District integration at Girija Theatre, Thrissur, with real-time ticketing and dynamic pricing.

- Website: https://www.movieclicks.in/
- Industry report: https://www.theatreworld.in/story/64/movieclicks-completes-api-integration-with-district-enabling-seamless-ticketing-and-fb-booking
- Potential value: the cinema-management system is closer to the authoritative inventory and booking ledger than a consumer-facing listing.
- Unknown: whether MovieClicks exposes any read-only reporting/export API to an independent data publisher; whether it can provide seat-level states, paid/held/blocked distinctions, ticket-category price, and historical snapshots.
- Status: research lead only; no access or integration verified.

### 3. BookMyShow public listing monitor projects — insufficient for Dugout's seat-level sales goal

A public GitHub project documents showtime discovery and ticket-category availability/prices using the BMS buy-tickets page's data. Its stated purpose is ticket-opening and availability alerts. This does not establish individual seat-level inventory, paid-sale proof, or permission for Dugout to automate the source.

- Reference: https://github.com/viswanathanTJ/BookMyShow-Monitor
- Do not promote category-level availability into tickets sold or gross.

### 4. BMS Partner publisher data sharing — not the same as cinema sales access

A BookMyShow customer case study describes API-based data sharing with publisher partners through a governed OpenSharing workflow. That concerns publisher/movie-event data distribution and does not establish access to cinema seat inventory or ticket sales.

- Reference: https://www.databricks.com/customers/bookmyshow/genie
- Do not treat this as a seat-map or box-office reporting API.

## Engineering decision

1. Keep BMS automated collection disabled until a documented, authorized read-only route is available.
2. Keep the customer-app screenshot as manual evidence of the visible seat map, statuses, and category prices only.
3. Preserve separate fields for available, selected-by-user, sold/taken, held, blocked, and unknown. Never infer a paid sale from a grey/unavailable seat.
4. Keep ticket base price, platform convenience fee, taxes, and customer payable as separate amounts. Gross estimates must disclose their basis.
5. Prioritize verification of a cinema-management system integration only if it can supply show-level inventory and sales semantics with explicit access rights.
6. Do not alter the separate Dugout UK Cineworld tracker.

## Current status

No new live data feed, partner access, API credential, or automated seat-level capture was obtained by this research. This document records leads and prevents unverified routes from being treated as working integrations.
