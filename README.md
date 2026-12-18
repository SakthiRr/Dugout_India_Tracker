# Dugout India Tracker

A movie-selected **advance-sales tracking** system for cinemas across India.

The project is designed to build verified coverage across multiplexes, regional chains and independent/single-screen theatres. It is not a general movie discovery or showtime listing product.

## Core goals

- Maintain a national cinema, theatre and individual-screen registry.
- Discover selected movies' showtimes across booking platforms and direct cinema systems.
- Capture individual seat labels and observed seat states where the source exposes them.
- Capture ticket categories, displayed prices and observable discounts/offers.
- Store timestamped snapshots for historical sales movement and estimated gross.
- Track coverage and failures explicitly. Never turn missing data into zero sales.

## Data integrity rules

- Fine-grained seat states are source observations: `available`, `booked`, `held`, `blocked`, `not_for_sale`, `unavailable_unknown`, or `unknown`. The new `seat_state_snapshots` table is canonical; the older `seat_snapshots` table is retained for compatibility.
- A seat becoming unavailable is not automatically proof of a sale or a theatre block. Only explicit source labels/documented codes can classify booked, held, blocked or not-for-sale states.\n- Ambiguous values such as `taken` or `sold_or_taken` are stored as `unavailable_unknown`; they do not contribute to booked counts or gross estimates.\n- Each detailed seat snapshot stores its evidence grade and original source status.
- Keep platform, cinema, screen, showtime and source identifiers separately.
- Preserve raw source payloads where permitted, alongside normalized records.
- Gross is an estimate unless transaction-level paid amounts and discounts are available.
- Distinguish directory coverage, showtime coverage, seat-map coverage and price coverage.

## Initial implementation phases

1. Database schema and manual validation workflow.
2. PVR/INOX proof of concept: cinema discovery, sessions and individual seat maps.
3. Price and offer investigation for PVR/INOX.
4. BookMyShow and District adapters, subject to each platform's permission and source-access rules.
5. Regional platforms, direct cinema systems and independent theatres.
6. Historical sales validation and broader national coverage.

## Run locally

Requires Python 3.11+.

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Current verification status

**No live cinema/platform coverage is verified.** Previous GitHub-hosted probes returned access blocks or had no permission evidence. The validation workflow has therefore been changed to offline-only: it runs tests and produces a source-readiness report but does not contact booking platforms. A green workflow run is not a live capture.

No scheduled collection is enabled. Do not re-enable a provider probe until written permission or another clearly permitted access route is recorded in `config/source_registry.json`.

## Project structure

- `config/`: selected movies and collector configuration.
- `data/`: local SQLite database (not committed).
- `sql/`: database schema.
- `src/`: collector and database code.
- `tests/`: offline validation tests.
- `.github/workflows/`: offline validation and reporting.

## District source status

District's published MCP manifest says third-party apps built on its MCP server are not permitted without an integration discussion. Dugout therefore does not call the District MCP endpoint. The repository includes a raw JSON import utility for payloads obtained through an authorised workflow; imports remain unreviewed and are not converted into sales or seat records automatically.

See [the source strategy](docs/next-source-strategy.md) before attempting any District integration. The shared adapter layer includes an [authorized manual JSON intake adapter](docs/manual-json-adapter.md); it archives permitted exports as unreviewed raw evidence only and does not infer sales.

## Provider-independent source registry

The provider/source status and capability ledger is maintained in [`config/source_registry.json`](config/source_registry.json). It separates access permission from advertised data features and records blocked, permission-required and untested sources without treating missing data as zero. See the [source registry guide](docs/source-registry.md). Generate a source-readiness report with the [Source Readiness Report workflow](../../actions/workflows/source-readiness-report.yml), or run `PYTHONPATH=src python -m dugout_india.source_report` locally. The report is an access/capability inventory only; it does not collect booking data.

## Show identity and replacement handling

The [show identity helper](src/dugout_india/collectors/session_identity.py) separates a scheduled slot (venue + date + timezone-aware start time) from the exact provider session revision. If a cinema replaces a session but keeps the same start time, the change is classified as a replacement rather than a second show. A show is classified as removed only when the source has completed discovery for that venue/date; failed or partial discovery must never be treated as removal.

## Seat-map snapshot and history layer

The first reusable seat-level history component is implemented in [`seatmap_history.py`](src/dugout_india/collectors/seatmap_history.py). It normalizes full seat-map captures, keeps available/booked/held/unknown states separate, and compares two snapshots by stable seat identity. It is covered by offline tests. This component does not make live requests and does not claim paid-sale proof. See [seat-map snapshot history](docs/seatmap-snapshot-history.md).

## Reference project review

We reviewed public implementations of [Madanapalle Theatre Collection Tracker](https://github.com/sathvikm9/Madanapalle) and [seatfinder](https://github.com/AyushRajSinghParihar/seatfinder). The [reference-project review](docs/reference-project-review.md) records their demonstrated design patterns, Android-only limitations, licence/access cautions, and the next real-capture milestone.

## BookMyShow capture-route review

The [BMS capture-route review](docs/bms-capture-route-review.md) records inspection of public BMS monitoring projects, what their code actually captures, why category-level show availability is not seat-level sales, and the permission/technical gates required before Dugout can run a live BMS collector. BMS remains blocked in the source registry; no live BMS capture is claimed.

## Direct cinema-system access leads

The [provider access leads and pilot plan](docs/provider-access-leads.md) documents official CiniCloud and Vista integration routes, India contact paths, the exact read-only data request, security requirements and acceptance criteria. These are research leads only; no vendor or cinema has granted Dugout access yet.


## Offline seat-map JSON import

The history layer now includes an offline importer for a completed, permitted seat-map JSON export. It validates the show/seat-map envelope, rejects common credential fields, stores an immutable snapshot and writes a diff when a previous capture exists. It does not contact booking platforms or prove paid sales. See the [import guide](docs/seatmap-json-import.md).
