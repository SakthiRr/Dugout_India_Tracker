# BookMyShow Advance-Gross Reference Investigation

Investigation date: 2026-12-16

## Finding

A public GitHub project demonstrates movie-wise, city-wise BookMyShow advance-booking aggregation with per-show records, category prices, historical snapshots and gross estimates:

- Repository: https://github.com/jagadeeshyarra/boxoffice-data
- README: https://github.com/jagadeeshyarra/boxoffice-data#readme
- BMS data layout: `data/bms/<movie>/<city>/<date>.json`
- Summary index: `data/index.json`

The repository tracks Jailer 2 and The Paradise in its BMS data tree. The Jailer 2 sample for 2026-10-15 contains BMS data for Bengaluru, Chennai and Hyderabad.

## Verified Jailer 2 sample

Values read directly from the three committed JSON files:

| City | Gross estimate | Seats taken | Shows | Location records |
|---|---:|---:|---:|---:|
| Bengaluru | ₹2,58,77,655 | 51,698 | 202 | 81 |
| Chennai | ₹1,04,01,197 | 57,556 | 201 | 59 |
| Hyderabad | ₹1,41,09,300 | 54,703 | 228 | 67 |
| **Combined** | **₹5,03,88,152** | **1,63,957** | **631** | **207 city-location records** |

This is a sum of the three city summaries, not an all-India figure. Location records are summed across cities and should not be interpreted as 207 unique cinema businesses nationally.

The individual show rows contain session ID, venue ID/name, event name, show time, screen, seats taken, capacity, gross, category-wise price/sold/total and read timestamp. The Chennai file has 201 show rows and 230 history entries.

## Critical implementation detail

The repository README and `collector/run.js` explicitly state:

- BookMyShow JSON files are published by a Chrome extension.
- The scheduled GitHub Actions collector does not collect BMS.
- The scheduled collector indexes existing BMS files into `data/index.json`.
- Its stated gross formula is seats taken × base ticket price, excluding convenience fee.
- "Taken" includes seats on hold.

Therefore:
- This is strong evidence that BMS movie-wise advance gross estimation has been implemented by another developer.
- It is not evidence of verified paid transactions.
- Held/blocked seats may inflate the gross estimate.
- It is not a continuously automated BMS GitHub Actions collector.
- The sample Jailer 2 BMS summaries were last updated on 2026-10-23; they are stale as of this investigation on 2026-12-16.
- The project does not establish a complete India-wide total.

## Other established tracking approaches

- Films Discourse says it tracks shows city by city across cinemas in India, adding tickets and money by show; it explicitly labels coverage as tracked cities, not complete India coverage: https://filmsdiscourse.com/data-sources/
- Sacnilk describes its own independent theatre-level tracking and estimates, while noting that complete real-time nationwide coverage is unavailable and that its collection technology/formulas are proprietary: https://www.sacnilk.com/data-sources-and-estimation
- Sacnilk's advance-booking explanation distinguishes blocked seats from tickets confirmed by a buyer: https://www.sacnilk.com/news/advance-booking-decoded-what-pre-sales-really-predict-about-a-films-opening

## What Dugout should learn

1. Separate browser-based BMS observation/capture from GitHub-hosted aggregation and reporting.
2. Preserve raw per-show observations and timestamped history, not only totals.
3. Store category-level prices and counts; do not apply one average price to every seat.
4. Track seats taken separately from verified paid tickets; explicitly mark holds/blocks as uncertain.
5. Publish city coverage and capture timestamps alongside every gross total.
6. Do not claim all-India coverage from selected cities.
7. Do not copy another project's extension, code or collected data without checking its licence and permissions. The public README does not document an authorization grant from BookMyShow.

## Recommended Dugout milestone

Before adopting this architecture, inspect the public repository's licensing and BMS capture workflow, and determine whether a permitted BMS observation method is available to Dugout. The target test is one movie, one city, one show, two timestamped captures, with category prices and a seat-change report. Do not label seats taken as paid sales.
