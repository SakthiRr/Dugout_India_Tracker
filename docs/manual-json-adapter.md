# Manual JSON adapter

The first executable adapter is the authorized offline-import route. It is
intended for exports a cinema/operator or platform has explicitly permitted
the user to obtain and share for this project.

## Run

```bash
PYTHONPATH=src python -c "from dugout_india.collectors.adapter import AdapterRegistry, CollectionRequest; from dugout_india.collectors.manual_json import ManualJsonImportAdapter; r=AdapterRegistry(); r.register(ManualJsonImportAdapter('data/tracker.db')); x=r.run('manual_import', CollectionRequest('Movie title', 'Tamil', '2026-12-18', metadata={'input_path':'data/incoming/export.json'})); print(x.to_dict())"
```

The input file must be a JSON export obtained through an authorized workflow.
Do not commit private exports, account data, credentials or personal information
to a public repository. Run the importer only in a private/local environment
with an appropriately protected database.

## What it does

- Rejects common credential fields before writing to the database.
- Stores a canonical JSON payload with SHA-256 digest and capture timestamp.
- Deduplicates identical payloads.
- Marks the payload unreviewed.
- Creates no normalized cinema, showtime, seat, price or sales records.
- Returns a partial result because raw archival is not validated booking coverage.

This adapter is a working offline intake path, not a live booking-platform
connector. Source permission and field validation remain mandatory.
