# India-wide collection architecture (30,000+ sessions)

## Objective

Support a selected movie across India when discovery returns tens of thousands of showtimes. The system must be resumable, deduplicate sessions across overlapping searches, preserve provenance, and report discovery coverage separately from seat-map coverage.

A target of 30,000 sessions is a capacity-planning target, not a claim that any provider currently exposes all 30,000 sessions or that Dugout has already collected them.

## Non-negotiable source boundary

- Use provider-approved APIs, MCP operations, documented feeds, or written server-to-server access.
- Do not transfer ChatGPT's authenticated District session into GitHub Actions.
- Do not bypass HTTP 403, bot protection, access controls, rate limits, or use cookie extraction, proxy rotation, or browser impersonation.
- Until a provider grants unattended credentials/allowlisting, District collection remains an assisted read-only ChatGPT-to-GitHub workflow.
- A provider seat state such as `sold` is booked/held evidence, not proof of a completed paid transaction.

## Logical pipeline

```text
Movie + date range
       |
       v
Discovery planner
       |
       +--> platform / state / city / date partitions
       |       |
       |       +--> provider-approved query filters / pagination / geographic tiles
       |       |
       |       v
       |    raw discovery pages + provenance
       |
       v
Session normalizer + deduplicator
       |
       v
Session registry (30k+ rows)
       |
       v
Seat-map work queue
       |
       +--> priority + rate-limit scheduler
       +--> bounded workers
       +--> retry / checkpoint / dead-letter states
       |
       v
Immutable batched snapshots
       |
       v
Movement + occupancy + price analytics
```

## Discovery partitioning

The planner should split work by:

1. Platform/provider.
2. State and city (or provider-supported geographic region).
3. Movie and requested date range.
4. Bounded provider filters such as cinema/operator name.
5. Provider pagination cursor or documented geographic tile, where supported.

Every request records its partition key, query/filter, cursor/page, timestamp, response status, returned count, and error. Overlapping filters are expected; deduplication removes duplicate sessions without discarding the source provenance.

Do not assume a city query or a set of operator-name filters is exhaustive. If the provider does not expose pagination or a complete cinema directory, label coverage as partial and list the missing/unsupported discovery dimensions. Do not invent page numbers, cursor parameters, or geographic search support that the provider does not document.

## Canonical session identity

Use a composite identity, not a movie title or cinema name:

- provider/platform code
- provider cinema ID
- provider session/show ID
- show date

Keep the provider's original IDs and raw discovery reference. If one provider reuses session IDs across dates or cinemas, the composite key prevents accidental merging. Cross-platform matches should be linked as possible equivalents, not collapsed into one source record.

## Queue states

Each discovered session has one durable state:

- `discovered`: normalized, not yet scheduled.
- `queued`: ready for a worker.
- `captured`: a valid seat-map snapshot is stored.
- `retryable_failed`: transient timeout/server error; retry after backoff.
- `permanent_failed`: invalid/unsupported response or exhausted retries; retain error evidence.
- `unavailable`: provider has no seat map for this session or it is no longer bookable.
- `expired`: showtime has passed; retain its history and stop live polling.

Workers must checkpoint each session independently. A failed batch must not cause successful sessions to be recollected. Enforce provider-specific concurrency and request-rate limits; start conservatively and increase only within documented limits or provider approval.

## Worker batching and storage

- Discovery pages are stored as raw, timestamped source payloads.
- Seat-map workers process small bounded batches and persist each successful result before acknowledging it.
- Retry only failed session IDs; use exponential backoff with jitter and a maximum attempt count.
- Keep immutable snapshots and calculate diffs from consecutive observations.
- Do not create one Git commit per seat map. Batch exports into date/platform shards (for example JSONL files split at a conservative size) and keep a manifest with record counts and checksums.
- Keep credentials out of the repository, logs, workflow inputs, and snapshot payloads.
- The current JSON-per-snapshot Git importer is suitable for a pilot, not yet proven as the long-term storage layer for hundreds of thousands of repeated snapshots. Before nationwide repeated polling, benchmark repository growth and move high-volume history to a database/object store with a small Git-tracked manifest if needed.

## Coverage and analytics

Publish separate counts for:

- cinemas discovered
- unique sessions discovered
- seat maps captured
- pending sessions
- retryable/permanent failures
- unavailable/expired sessions
- discovery partitions attempted and failed
- seat-map capture coverage = captured / eligible discovered sessions

For each seat-map snapshot, preserve available, booked, held, blocked, wheelchair, companion, and unknown states separately whenever the source provides them. Do not silently map every non-available state to paid sales.

Occupancy should use a verified capacity denominator and explicitly document excluded seat states. Estimated gross must state the price basis and must not be presented as actual collections unless transaction-level sales data is supplied by an authorised source.

## Implementation phases

### Phase 1 - Stabilise the pilot
- Make all GitHub write workflows rebase/retry after concurrent main-branch updates.
- Verify the pending five-snapshot import and reconcile the Dune: Part Three queue against the actual snapshot tree.
- Keep the current Chennai pilot as a repeatable end-to-end test.

### Phase 2 - Build a durable discovery registry
- Convert each provider discovery export into normalized session rows.
- Add partition/provenance records and composite session identity.
- Test duplicate merging across operator filters and overlapping city/region queries.
- Add explicit coverage and failure summaries.

### Phase 3 - Build a resumable seat-map scheduler
- Generate batches from pending session IDs.
- Add bounded workers, rate limits, checkpoints, retries, and per-session results.
- Keep the assisted District MCP route until official unattended access is available.

### Phase 4 - Scale and measure
- Benchmark 100, 1,000, 10,000 and 30,000 discovered sessions.
- Measure request latency, provider limits, worker throughput, snapshot size, database growth, and retry rate.
- Only then choose a production worker count and storage backend.

## Current known constraints

- District broad showtime lookup has returned at most 15 cinema records in a request in the current tests; filtered queries can expand discovery, but do not prove nationwide completeness.
- District MCP authentication available in ChatGPT is not available to GitHub Actions.
- The current Chennai discovery manifest contains 84 unique sessions from selected filters; it is a pilot dataset, not a nationwide discovery benchmark.
- No all-India collector or 30,000-session throughput has been verified yet.

## Implemented pilot components (23 Dec 2026)

- `session_registry.py` normalizes discovery exports into a deduplicated JSONL registry keyed by platform, movie, show date, cinema ID, and session ID. It merges discovery provenance, enriches cinema addresses from the cinema directory, and marks sessions as captured, incoming, pending, or expired.
- `district-session-registry.yml` rebuilds the registry whenever discovery exports or registry code change.
- `session_batch_planner.py` turns only pending sessions into bounded work batches (default 50; configurable from 1 to 500). It is a planning tool, not a seat-map fetcher.
- `district-seatmap-batches.yml` validates the planner and writes batch manifests.
- GitHub write workflows now refresh their local base from the latest `main` before committing generated data, so identical concurrent outputs can be recognized as already persisted rather than causing add/add rebase conflicts.

Verified Chennai pilot registry:
- 84 unique sessions across 25 cinemas from one District discovery export.
- 49 sessions have persisted seat-map snapshots.
- 35 remaining sessions are expired because their show date/time has passed.
- 0 currently eligible pending seat-map sessions; therefore the batch planner correctly generated 0 batches.

These counts describe the Chennai pilot only. The next scale milestone is to obtain/assemble an authoritative nationwide cinema directory and run documented provider discovery partitions across state, city, and date. A partition planner can track what was queried, but cannot manufacture provider pagination or nationwide coverage where the provider does not expose it.
