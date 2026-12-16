# Provider access leads: direct cinema systems

Research date: 16 December 2026.

Purpose: identify legitimate routes to a read-only pilot for Dugout India Tracker. A public API document or vendor contact is not permission to access a cinema tenant. Do not make production calls until the cinema/operator and vendor authorize the project and issue credentials or a test environment.

## Priority 1: CiniCloud (India)

Official site: https://www.cinicloud.com/

Why it is a strong first approach:
- CiniCloud describes an end-to-end cinema management and ticketing platform covering theatre/location, screen, seat layout, scheduling, finance, reporting and analytics.
- Its public site advertises multi-channel ticketing and both single-screen and chain support.
- It identifies ARRS Multiplex as a customer testimonial.
- It provides a public discovery-call route and phone number: +91 8801590000.

What is not established:
- No public developer/API documentation was located in this review.
- No public read-only third-party API entitlement was found.
- Its published product claims do not establish that a cinema using CiniCloud has agreed to share data with Dugout.

Request:
1. Is there a documented partner/API or scheduled export for film, venue, screen and session data?
2. Can a cinema administrator authorize read-only access to seat-plan status and category prices?
3. Can a sandbox/demo tenant or a small single-cinema pilot be provided?
4. Can the provider supply timestamped snapshots or change events?
5. What are the commercial terms, data ownership rules, rate limits and retention restrictions?

Contact route: use the official discovery-call form on the CiniCloud website or call the published number. Do not treat a discovery-call booking as completed outreach.

## Priority 2: Vista Group / Vista Integration Platform

Official developer docs:
- https://developer.vista.co/integration-platform
- https://developer.vista.co/integration-platform/getting-started
- https://vista.co/partners
- https://vista.co/contact

Why it is technically promising:
- Vista's current Integration Platform lists standard APIs for films, sessions and seating.
- Its documentation describes backend-to-backend integrations.
- Access is tenant-controlled; a local Vista representative configures authorization and assigns any required API licences.
- Vista's public partner page invites third-party integration discussions.

India contact route:
- Vista's official contact page lists Bigtree Entertainment as its India business partner and publishes its Mumbai office details and phone number (+91 22 6508 8960).
- This listing is a contact route only. It does not mean Bigtree has approved Dugout, nor that a cinema's Vista tenant can be accessed without its operator's consent.

What is not established:
- No credentials, tenant, sandbox or data-sharing permission exists for Dugout.
- The public documentation does not promise that every endpoint is enabled for every cinema.
- Some API functions may require additional licences and rate-limit configuration.

Request:
1. Which Indian cinema operators currently run Vista systems and can sponsor a read-only integration?
2. Can a tenant administrator provision a sandbox and an API identity scoped to a test cinema?
3. Which endpoints expose cinema, film, sessions, ticket categories/prices and seat-plan availability?
4. Is seat availability exposed as a point-in-time plan, and what do the statuses mean (sold, held, blocked, unavailable)?
5. Can an operator-approved integration expose historical snapshots or a reporting/export feed?
6. What partner agreement, licence, security review and fees are required?

Important: use only documented tenant authorization. Do not attempt undocumented endpoints, token guessing, browser-session reuse or access workarounds.

## Priority 3: Cinema operators using these systems

The cinema operator is the data owner and must approve the pilot even when a software vendor supplies the API.

Ask one operator to sponsor a test:
- one cinema location;
- one selected movie;
- one or two show sessions;
- read-only access;
- no customer personal data;
- no booking, cancellation or payment operations;
- a limited test window with an agreed polling interval.

A single-screen or small multiplex pilot is sufficient. Do not start with a nationwide request.

## Exact minimum data contract for a pilot

| Data | Required fields |
|---|---|
| Venue | operator, venue ID, venue name, city/state |
| Screen | screen ID/name, seat-layout ID |
| Movie | provider film ID, title, language |
| Session | stable slot ID, provider session/revision ID, local start time with timezone |
| Ticket category | category ID/name, displayed price, taxes/fees if separately exposed |
| Seat observation | seat ID/label, row, category/area, source status |
| Snapshot | capture timestamp, source, completeness flag, raw response reference |
| Errors | source error/status, partial/blocked indicator |

No customer names, phone numbers, email addresses, payment details, booking references or other personal data are needed.

## Acceptance criteria before declaring success

1. Written authorization from the operator and, where required, vendor.
2. A sandbox or scoped read-only credential.
3. One real cinema/movie/session returned by the authorized source.
4. A seat map and ticket categories/prices returned where the source supports them.
5. Two timestamped captures with a reproducible difference report.
6. A documented explanation of seat statuses and what cannot be inferred.
7. No claim of paid ticket sales unless transaction-level paid-sale evidence is separately authorized and supplied.

## Android/GitHub operating model

- Keep source credentials in GitHub Actions secrets; never commit them or include them in artifacts.
- Run scheduled collection on GitHub-hosted runners only after the provider approves the polling pattern.
- Store raw permitted responses and normalized snapshots as separate records.
- Keep a source-health report so blocked/partial results cannot become zero bookings.
- Manage repository changes, secrets and workflow runs from the GitHub Android web/app interface.
- Do not require Termux, a local PC, a browser extension or a continuously running phone.

## Decision

Contact CiniCloud first for a small Indian cinema pilot because its public product description explicitly covers theatre scheduling, screen/seat-layout management and finance/reporting. In parallel, approach Vista through its documented integration route and listed India business partner. Neither lead is an active integration until written approval and scoped credentials are received.
