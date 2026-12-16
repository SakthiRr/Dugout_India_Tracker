# Reference project review: working cinema trackers

Reviewed: 16 December 2026.

This review compares two public repositories with Dugout India Tracker. It is an implementation study, not confirmation that their upstream access methods are permitted for reuse.

## Executive decision

Use the repositories as **design references**, not as drop-in collectors.

- **Madanapalle** is the closest reference for theatre-level collection snapshots, show identity, cutoff-aware capture, audit trails and a dashboard.
- **seatfinder** is the closest reference for normalized seat maps, provider-specific parsing, stable JSON output and explicit error states.
- Neither project provides a ready-made, permission-cleared, nationwide collector that can simply be deployed by Dugout.
- Do not copy Madanapalle code: its public repository currently has no declared licence.
- seatfinder declares MIT, but its documented BookMyShow transport includes TLS-profile impersonation and optional proxy support. Do not port those access-evasion techniques into Dugout. Any use of MIT-licensed code would also require retaining the licence and copyright notice.

## 1. Madanapalle Theatre Collection Tracker

Repository: https://github.com/sathvikm9/Madanapalle  
Dashboard: https://sathvikm9.github.io/Madanapalle/

### What the README and codebase describe

The README lists six configured Madanapalle venues:

- Sri Krishna (SKMD)
- Sai Chitra (SCM)
- Ravi (RTDM)
- ASR (ASRM)
- Mini Siddartha (MSDR)
- Sunil (SUTD)

It describes session discovery through BookMyShow, TicketNew and District, with final-minute seat captures, category-level counts and prices, timestamped snapshots, retries, replacement/removal tracking and an audit log.

Important source distinctions in its own documentation:

- BookMyShow is the primary source for five configured theatres.
- Sai Chitra uses a District seat layout.
- TicketNew is described as an estimated summary fallback when the District live attempt fails.
- Its displayed collection calculation applies a ₹5 deduction to each listed ticket category. That is the project's own accounting rule, not a universal gross formula.
- An unavailable seat is not necessarily a paid sale; held or operationally blocked seats can appear unavailable.

### Architecture and the major limitation for Dugout

The documented production design is not GitHub Actions-only:

1. A Chrome extension captures pages in a normal local Chrome session.
2. A durable local outbox protects captures before upload.
3. A Cloudflare Worker and D1 database store snapshots and audit events.
4. GitHub Pages serves the dashboard.
5. The capture agent is expected to run on an always-on Mac/PC.

Its architecture document explicitly says GitHub Actions schedules are not precise enough for final-minute capture. The Pages workflow deploys the frontend; it is not the live booking collector.

This is a major mismatch with Dugout's Android-only operating constraint. We should not adopt a design that silently requires an always-on desktop computer.

### What Dugout should learn

- Keep a stable show-slot identity separate from a session/revision identity.
- Preserve every capture attempt and failure with timestamps.
- Keep a successful backup snapshot if the final attempt fails.
- Store raw observed seat states and category prices before calculating totals.
- Track removed/replaced sessions explicitly.
- Keep estimated fallback figures separate from live seat-map captures.
- Treat the collector and dashboard as separate systems.

### What remains unverified

The README reports live inspections and describes production operation, and the public repository has recent commits and successful dashboard deployment runs. Those facts do not independently prove continuous live capture or the accuracy of every reported collection. The public workflow evidence inspected here includes a successful Pages deployment; that is not evidence of a successful live booking capture.

## 2. seatfinder

Repository: https://github.com/AyushRajSinghParihar/seatfinder

### What it does

The README describes a read-only command-line tool for live BookMyShow and District seat availability. It provides:

- city, movie and date discovery;
- showtime summaries;
- individual seat-map parsing;
- seat-area and price information;
- normalized statuses such as available, accessible, booked, held and unknown;
- stable show IDs;
- JSON output and NDJSON watch events;
- explicit warning and exit-code handling;
- offline fixture-based tests.

It is a seat-availability tool, not a historical box-office tracker. It does not by itself provide a durable national theatre registry, verified paid transactions or a complete historical collection database.

### Licence and access caution

The repository declares the MIT licence. That is a permissive software licence, subject to preserving the licence and copyright notice when redistributing covered code.

However, its README describes TLS fingerprint profiles, proxy support and BookMyShow seat-map decryption. Dugout will not copy or use fingerprint spoofing, proxy rotation or other access-control workarounds. A public repository and an open-source licence do not grant permission to automate a third-party booking service.

### What Dugout should learn

- Use a stable, documented JSON contract between collectors and the database.
- Represent each seat with an explicit status, not a binary sold/available assumption.
- Keep provider warnings and partial failures alongside successful show results.
- Keep seat-map parsing separate from show discovery and presentation.
- Build offline fixtures from permitted sample payloads to test parser behaviour.
- Record the source and capture timestamp for every observation.

## 3. Comparison with Dugout India Tracker

| Capability | Madanapalle | seatfinder | Dugout today |
|---|---|---|---|
| Live show discovery | Described for configured venues | Yes, as documented by project | Not verified |
| Individual seat maps | Described for live capture | Yes, as documented by project | Not verified |
| Category prices | Described | Included in seat blocks | Not verified |
| Historical snapshots | Yes, documented | Watch stream only; no full archive system | Schema/framework only |
| Session replacement tracking | Yes | Stable IDs; not a collection archive | Not verified |
| Multi-venue coverage | Six named local venues | City/provider query scope | National target, no live coverage |
| Android-only operation | No; documented always-on Mac/PC Chrome agent | CLI; Android compatibility not established here | GitHub-first target |
| Reusable licence | No licence declared | MIT | Our own code |

## 4. Practical implementation decision for Dugout

Do not add another generic framework. Work towards one real, permitted proof of capture.

### Milestone A - data contract

Keep Dugout's existing fail-closed source registry and adapter result contract. Add only the missing normalized observation model needed for:

- venue and screen;
- movie and show slot;
- provider session/revision;
- category and displayed price;
- seat label, row, area and observed status;
- capture timestamp and source;
- raw-payload reference and parser version.

Do not mark a seat as a verified paid sale merely because it is unavailable.

### Milestone B - source access

Prioritize sources that explicitly permit the required read-only integration:

1. A cinema/operator willing to provide a test feed or written permission.
2. A cinema software vendor willing to authorize a read-only pilot.
3. A booking platform only after its published integration process grants permission.

Do not deploy a blocked collector, use another developer's credentials, or reproduce anti-bot workarounds.

### Milestone C - one real capture

The first success criterion is one authorized movie/show capture containing:

- confirmed venue and screen;
- confirmed movie and session;
- actual showtime;
- seat-level status if the source exposes it;
- category-level prices;
- capture timestamp;
- raw source evidence;
- explicit errors for any missing fields.

Repeat the capture later and compare the two snapshots. Only then calculate observed booking movement and an explicitly labelled estimate.

### Milestone D - expand only after proof

Once the first source works reliably, add more sessions and venues using the same proven provider path. Maintain separate coverage counts for venue discovery, show discovery, seat maps, prices and historical snapshots.

## Bottom line

Madanapalle demonstrates a detailed collection workflow, but its documented always-on desktop collector does not fit Dugout's Android-only constraint and its code has no declared reuse licence. seatfinder demonstrates useful seat-map and JSON design patterns under MIT, but it is not a historical sales tracker and its documented transport workarounds are not suitable for Dugout.

The next meaningful milestone is still **one real, authorized capture**, not another round of offline tests.
