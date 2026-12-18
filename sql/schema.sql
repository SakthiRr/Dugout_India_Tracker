PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS platforms (
    platform_id INTEGER PRIMARY KEY,
    platform_code TEXT NOT NULL UNIQUE,
    platform_name TEXT NOT NULL,
    platform_type TEXT NOT NULL,
    base_url TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS cinema_operators (
    operator_id INTEGER PRIMARY KEY,
    operator_name TEXT NOT NULL,
    operator_code TEXT UNIQUE,
    website TEXT
);
CREATE TABLE IF NOT EXISTS theatres (
    theatre_id INTEGER PRIMARY KEY,
    operator_id INTEGER REFERENCES cinema_operators(operator_id),
    canonical_name TEXT NOT NULL,
    address TEXT,
    locality TEXT,
    city TEXT NOT NULL,
    district TEXT,
    state TEXT NOT NULL,
    postal_code TEXT,
    latitude REAL,
    longitude REAL,
    status TEXT NOT NULL DEFAULT 'unverified',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_theatres_city_state ON theatres(city, state);
CREATE TABLE IF NOT EXISTS theatre_platform_listings (
    listing_id INTEGER PRIMARY KEY,
    theatre_id INTEGER NOT NULL REFERENCES theatres(theatre_id),
    platform_id INTEGER NOT NULL REFERENCES platforms(platform_id),
    platform_theatre_id TEXT,
    listing_url TEXT,
    first_seen_at TEXT,
    last_seen_at TEXT,
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    UNIQUE(platform_id, platform_theatre_id)
);
CREATE TABLE IF NOT EXISTS screens (
    screen_id INTEGER PRIMARY KEY,
    theatre_id INTEGER NOT NULL REFERENCES theatres(theatre_id),
    canonical_screen_name TEXT NOT NULL,
    source_screen_id TEXT,
    format TEXT,
    capacity INTEGER,
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    UNIQUE(theatre_id, canonical_screen_name)
);
CREATE TABLE IF NOT EXISTS movies (
    movie_id INTEGER PRIMARY KEY,
    canonical_title TEXT NOT NULL,
    release_date TEXT,
    language TEXT,
    external_ids_json TEXT
);
CREATE TABLE IF NOT EXISTS collection_runs (
    run_id INTEGER PRIMARY KEY,
    platform_id INTEGER REFERENCES platforms(platform_id),
    collector_name TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    cinemas_discovered INTEGER NOT NULL DEFAULT 0,
    shows_discovered INTEGER NOT NULL DEFAULT 0,
    seatmaps_captured INTEGER NOT NULL DEFAULT 0,
    price_records_captured INTEGER NOT NULL DEFAULT 0,
    error_summary TEXT
);
CREATE TABLE IF NOT EXISTS showtimes (
    showtime_id INTEGER PRIMARY KEY,
    movie_id INTEGER NOT NULL REFERENCES movies(movie_id),
    theatre_id INTEGER NOT NULL REFERENCES theatres(theatre_id),
    screen_id INTEGER REFERENCES screens(screen_id),
    platform_id INTEGER NOT NULL REFERENCES platforms(platform_id),
    source_showtime_id TEXT NOT NULL,
    show_date TEXT NOT NULL,
    show_time TEXT,
    language TEXT,
    format TEXT,
    booking_url TEXT,
    first_seen_at TEXT,
    last_seen_at TEXT,
    UNIQUE(platform_id, source_showtime_id)
);
CREATE INDEX IF NOT EXISTS idx_showtimes_movie_date ON showtimes(movie_id, show_date);
CREATE TABLE IF NOT EXISTS seat_definitions (
    seat_id INTEGER PRIMARY KEY,
    showtime_id INTEGER NOT NULL REFERENCES showtimes(showtime_id),
    source_seat_id TEXT,
    row_label TEXT,
    seat_label TEXT,
    seat_category TEXT,
    UNIQUE(showtime_id, source_seat_id)
);
CREATE TABLE IF NOT EXISTS seat_snapshots (
    seat_snapshot_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES collection_runs(run_id),
    showtime_id INTEGER NOT NULL REFERENCES showtimes(showtime_id),
    seat_id INTEGER NOT NULL REFERENCES seat_definitions(seat_id),
    observed_at TEXT NOT NULL,
    seat_status TEXT NOT NULL CHECK (seat_status IN ('available', 'sold_or_taken', 'blocked_or_held', 'unknown')),
    source_status_code TEXT,
    displayed_price REAL,
    currency TEXT NOT NULL DEFAULT 'INR',
    raw_status_json TEXT,
    UNIQUE(run_id, seat_id)
);
CREATE INDEX IF NOT EXISTS idx_seat_snapshots_time ON seat_snapshots(showtime_id, observed_at);
CREATE TABLE IF NOT EXISTS price_categories (
    price_category_id INTEGER PRIMARY KEY,
    showtime_id INTEGER NOT NULL REFERENCES showtimes(showtime_id),
    source_category_id TEXT,
    category_name TEXT NOT NULL,
    UNIQUE(showtime_id, source_category_id)
);
CREATE TABLE IF NOT EXISTS price_snapshots (
    price_snapshot_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES collection_runs(run_id),
    showtime_id INTEGER NOT NULL REFERENCES showtimes(showtime_id),
    price_category_id INTEGER REFERENCES price_categories(price_category_id),
    observed_at TEXT NOT NULL,
    listed_price REAL,
    convenience_fee REAL,
    currency TEXT NOT NULL DEFAULT 'INR',
    availability_count INTEGER,
    dynamic_pricing INTEGER,
    offer_text TEXT,
    offer_amount REAL,
    offer_type TEXT,
    raw_price_json TEXT
);
CREATE TABLE IF NOT EXISTS coverage_observations (
    coverage_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES collection_runs(run_id),
    theatre_id INTEGER REFERENCES theatres(theatre_id),
    screen_id INTEGER REFERENCES screens(screen_id),
    showtime_id INTEGER REFERENCES showtimes(showtime_id),
    platform_id INTEGER REFERENCES platforms(platform_id),
    observed_at TEXT NOT NULL,
    coverage_type TEXT NOT NULL CHECK (coverage_type IN ('directory', 'showtimes', 'seatmap', 'prices', 'offers')),
    status TEXT NOT NULL CHECK (status IN ('verified', 'partial', 'unavailable', 'blocked', 'failed', 'unknown')),
    details TEXT
);


-- Raw source imports are retained for later, permission-aware mapping.
-- They are not treated as normalized showtime, seat, price, or sales records.
CREATE TABLE IF NOT EXISTS raw_source_payloads (
    payload_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES collection_runs(run_id),
    platform_id INTEGER NOT NULL REFERENCES platforms(platform_id),
    captured_at TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL UNIQUE,
    source_note TEXT,
    review_status TEXT NOT NULL DEFAULT 'unreviewed'
        CHECK (review_status IN ('unreviewed', 'reviewed', 'rejected')),
    payload_json TEXT NOT NULL CHECK (json_valid(payload_json))
);
CREATE INDEX IF NOT EXISTS idx_raw_source_payloads_platform_time
    ON raw_source_payloads(platform_id, captured_at);

-- Fine-grained seat states. This table supersedes the coarse legacy seat_snapshots
-- table for new collectors; legacy rows remain readable for backwards compatibility.
CREATE TABLE IF NOT EXISTS seat_state_snapshots (
    state_snapshot_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES collection_runs(run_id),
    showtime_id INTEGER NOT NULL REFERENCES showtimes(showtime_id),
    seat_id INTEGER NOT NULL REFERENCES seat_definitions(seat_id),
    observed_at TEXT NOT NULL,
    seat_status TEXT NOT NULL CHECK (seat_status IN (
        'available', 'booked', 'held', 'blocked',
        'not_for_sale', 'unavailable_unknown', 'unknown'
    )),
    status_evidence TEXT NOT NULL DEFAULT 'unknown'
        CHECK (status_evidence IN ('explicit_source_label', 'verified_source_code', 'inferred', 'unknown')),
    source_status_code TEXT,
    displayed_price REAL,
    currency TEXT NOT NULL DEFAULT 'INR',
    raw_status_json TEXT,
    UNIQUE(run_id, seat_id)
);
CREATE INDEX IF NOT EXISTS idx_seat_state_snapshots_time
    ON seat_state_snapshots(showtime_id, observed_at);
CREATE INDEX IF NOT EXISTS idx_seat_state_snapshots_status
    ON seat_state_snapshots(showtime_id, seat_status, observed_at);
