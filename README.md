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

- Seat states are source observations: `available`, `sold_or_taken`, `blocked_or_held`, or `unknown`.
- A seat becoming unavailable is not automatically proof of a sale.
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

The initial GitHub Actions workflow is manual only. No scheduled collection is enabled.

## Current verification status

No live cinema/platform coverage is considered verified yet. The PVR/INOX API integration must pass a live, permitted test before it is treated as operational.

See [Phase 1 source verification](docs/phase1-source-verification.md) for the provider decision matrix and [Phase 2 PVR validation guide](docs/phase2-pvr-validation.md) for the collector changes and live-test instructions. Run the dedicated [PVR INOX Seat Map Validation](../../actions/workflows/pvr-seatmap-validation.yml) workflow manually to test one movie/date.

## Project structure

- `config/`: selected movies and collector configuration.
- `data/`: local SQLite database (not committed).
- `sql/`: database schema.
- `src/`: collector and database code.
- `tests/`: offline validation tests.
- `.github/workflows/`: manual workflows.

## District source status

District's published MCP manifest currently says third-party apps built on its MCP server are not permitted without an integration discussion. Dugout therefore does not call the District MCP endpoint. The repository includes a raw JSON import utility for payloads obtained through an authorised workflow; imports remain unreviewed and are not converted into sales or seat records automatically.

See [the source strategy](docs/next-source-strategy.md) before attempting any District integration. The shared adapter layer now includes an [authorized manual JSON intake adapter](docs/manual-json-adapter.md); it archives permitted exports as unreviewed raw evidence only and does not infer sales.

## Provider-independent source registry

The provider/source status and capability ledger is maintained in [`config/source_registry.json`](config/source_registry.json). It separates access permission from advertised data features and records blocked, permission-required and untested sources without treating missing data as zero. See the [source registry guide](docs/source-registry.md). Generate a downloadable readiness report with the [Source Readiness Report workflow](../../actions/workflows/source-readiness-report.yml), or run `PYTHONPATH=src python -m dugout_india.source_report` locally. The report is an access/capability inventory only; it does not collect booking data.

## Reference project review

We reviewed public implementations of [Madanapalle Theatre Collection Tracker](https://github.com/sathvikm9/Madanapalle) and [seatfinder](https://github.com/AyushRajSinghParihar/seatfinder). The [reference-project review](docs/reference-project-review.md) records what their published designs demonstrate, what does not fit Dugout's Android-only constraint, licence/access cautions, and the next real-capture milestone.