# Offline seat-map JSON import

The seat-map history layer can now ingest a completed JSON export without making a network request.

## Required envelope

Save a UTF-8 JSON file with a top-level `show` object and `seat_map` object:

```json
{
  "show": {
    "movie": "Avengers: Doomsday",
    "city": "Chennai",
    "venue": "INOX: The Marina Mall",
    "starts_at": "2026-12-17T23:50:00+05:30",
    "screen": "Screen 1",
    "format": "2D"
  },
  "seat_map": {
    "platform": "district",
    "show_id": "provider-session-id",
    "fetched_at": "2026-12-16T12:00:00+05:30",
    "areas": [
      {"code": "CLUB", "name": "Club", "price": 210.98}
    ],
    "rows": [
      {
        "label": "A",
        "seats": [
          {
            "number": "1",
            "area_code": "CLUB",
            "area_name": "Club",
            "status": "available",
            "price": 210.98
          },
          {
            "number": "2",
            "area_code": "CLUB",
            "area_name": "Club",
            "status": "booked",
            "price": 210.98
          },
          {
            "number": "3",
            "area_code": "CLUB",
            "area_name": "Club",
            "status": "held",
            "price": 210.98
          }
        ]
      }
    ]
  }
}
```

Supported normalized seat states are `available`, `booked`, `held`, `blocked`, `not_for_sale`, `unavailable_unknown` and `unknown`. The aliases `accessible` and `open` normalize to `available`. Ambiguous labels such as `taken`, `unavailable` and `sold_or_taken` become `unavailable_unknown`, never booked. Truly missing/unknown status remains `unknown`. Every seat needs a stable row and seat number; the area code is included in its identity when available.

## Run

```bash
PYTHONPATH=src python -m dugout_india.collectors.seatmap_import \
  --input path/to/capture.json \
  --data-dir data \
  --source-note "Permitted manual export"
```

The importer creates an immutable file under `data/snapshots/<platform>/<show_id>/<timestamp>.json`. If a prior snapshot exists for the same show, it also creates a transition report under `data/diffs/`. Reusing the same timestamp is rejected rather than overwriting history.

The importer rejects common credential fields (tokens, passwords, OTPs and cookies). Do not put login material or personal customer information in an export. The `source_note` is descriptive metadata only: the importer cannot verify permission or authenticity. Use only a source export obtained through a permitted workflow.

## Interpretation limits

- This is an offline file importer, not a District or BookMyShow live connector.
- It does not authenticate to, scrape, or call any booking platform.
- A `booked` state is an observed provider label, not proof of a completed paid transaction.
- `held`, `blocked`, `not_for_sale`, `unavailable_unknown` and `unknown` remain separate and are never counted as booked.\n- A provider `booked` label is still not proof of a completed paid transaction.
- Price multiplied by booked-status seats is a labelled estimate, not confirmed gross or customer payable.
- A second capture is required before any movement/diff can be produced.


## Run from GitHub on Android

1. Add the permitted export JSON to the repository at `data/incoming/capture.json` (or another `.json` file inside `data/incoming/`).
2. Open **Actions → Import Seat Map Snapshot → Run workflow**.
3. Enter that exact repository path and a short non-sensitive source note, then run it.
4. The workflow validates and imports the file, then commits the immutable snapshot and any diff under `data/snapshots/` and `data/diffs/`.

The workflow does not fetch booking data. It only processes the JSON file you placed in the repository. The incoming file remains in the repository, so do not upload credentials, customer details, or data you are not permitted to retain. Re-importing an identical timestamp is intentionally rejected to protect snapshot history.
