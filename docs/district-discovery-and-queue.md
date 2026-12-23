# District movie discovery and seat-map queue

## Discovery strategy

District `consumer.movie_showtimes` may return a limited number of cinemas for a broad city query. For a city/movie/date batch, use several bounded `cinema_name` filters (for example PVR, INOX, AGS, Cinepolis and known local chains), then supplement them with overlapping geographic tiles to discover independents and chains not covered by the filters.

Merge results by cinema ID and by `(date, cinema_id, session_id)`. Keep each filter/tile as provenance. Do not assume the union is a complete city directory: report filters and tiles queried, failed queries, and the fact that coverage is bounded by the provider responses.

## Queue generation

Commit each raw discovery export under `data/discovery/district/`. The `District Discovery to Seat-map Queue` workflow normalizes its session rows into `data/queues/district/`. Each session is labelled:

- `captured`: a snapshot already exists under `data/snapshots/district/<session_id>/`.
- `incoming`: a seat-map envelope exists under `data/incoming/district/` but is not yet represented by a snapshot.
- `pending_seat_map`: no matching capture or snapshot was found.

The queue is a worklist, not a live collector. District authentication inside ChatGPT is not inherited by GitHub Actions. Use the connected read-only District MCP operation to fetch each seat map, then save its sanitized envelope to `data/incoming/district/`; the existing importer handles history and diffs.

## Run manually

1. Open GitHub repository Actions.
2. Select **District Discovery to Seat-map Queue**.
3. Choose **Run workflow**.
4. Enter the repository path of a discovery JSON file.
5. Run it and inspect the generated queue under `data/queues/district/`.

## Evidence limits

- A provider `available_seats` field is not a substitute for the individual seat map.
- `sold` is booked/held according to the provider, not verified paid sales.
- A discovery result does not establish complete city or national coverage.
- The queue does not fetch or reserve seats and performs no booking actions.